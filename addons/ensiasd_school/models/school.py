from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class Filiere(models.Model):
    _name = "ensiasd.filiere"
    _description = "Filière"

    name = fields.Char("Intitulé", required=True)
    code = fields.Char("Code", required=True)
    module_ids = fields.One2many("ensiasd.module", "filiere_id", string="Modules")

    _code_uniq = models.Constraint("unique(code)", "Ce code de filière existe déjà.")


class Module(models.Model):
    _name = "ensiasd.module"
    _description = "Module d'enseignement"

    name = fields.Char("Intitulé", required=True)
    code = fields.Char("Code", required=True)
    filiere_id = fields.Many2one("ensiasd.filiere", "Filière", required=True)
    semester = fields.Selection([(f"S{i}", f"S{i}") for i in range(1, 7)], "Semestre")
    hours = fields.Integer("Volume horaire")
    teacher_id = fields.Many2one("hr.employee", "Professeur")

    _code_uniq = models.Constraint("unique(code)", "Ce code de module existe déjà.")


class Partner(models.Model):
    _inherit = "res.partner"

    is_student = fields.Boolean("Étudiant")
    cne = fields.Char("CNE", copy=False)
    birthdate = fields.Date("Date de naissance")
    filiere_id = fields.Many2one("ensiasd.filiere", "Filière")

    _cne_uniq = models.Constraint("unique(cne)", "Ce CNE est déjà utilisé.")


class Exam(models.Model):
    _name = "ensiasd.exam"
    _description = "Contrôle ou examen"
    _order = "date"

    name = fields.Char("Intitulé", required=True)
    type = fields.Selection([("controle", "Contrôle"), ("examen", "Examen")], "Type", required=True)
    module_id = fields.Many2one("ensiasd.module", "Module", required=True, ondelete="cascade")
    filiere_id = fields.Many2one(related="module_id.filiere_id", store=True, string="Filière")
    date = fields.Datetime("Date et heure", required=True)
    duration = fields.Float("Durée (h)", default=2.0)
    room = fields.Char("Salle")
    supervisor_ids = fields.Many2many("hr.employee", string="Surveillants")
    event_id = fields.Many2one("calendar.event", "Événement calendrier", readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        exams = super().create(vals_list)
        exams._sync_calendar()
        return exams

    def write(self, vals):
        res = super().write(vals)
        if {"name", "date", "duration", "room", "supervisor_ids"} & set(vals):
            self._sync_calendar()
        return res

    def _sync_calendar(self):
        Event = self.env["calendar.event"].sudo().with_context(
            no_mail_to_attendees=True, dont_notify=True, mail_create_nosubscribe=True)
        for exam in self:
            partners = exam.supervisor_ids.sudo().mapped("work_contact_id")
            vals = {
                "name": f"{exam.name} ({exam.module_id.code})",
                "start": exam.date,
                "stop": exam.date + timedelta(hours=exam.duration or 2),
                "location": exam.room,
                "partner_ids": [(6, 0, partners.ids)],
            }
            if exam.event_id:
                Event.browse(exam.event_id.id).write(vals)
            else:
                exam.event_id = Event.create(vals).id


class Grade(models.Model):
    _name = "ensiasd.grade"
    _description = "Note"

    student_id = fields.Many2one("res.partner", "Étudiant", required=True,
                                 domain=[("is_student", "=", True)], ondelete="cascade")
    exam_id = fields.Many2one("ensiasd.exam", "Épreuve", required=True, ondelete="cascade")
    module_id = fields.Many2one(related="exam_id.module_id", store=True, string="Module")
    score = fields.Float("Note /20", required=True)

    _one_grade = models.Constraint("unique(student_id, exam_id)", "Une seule note par étudiant et par épreuve.")
    _score_range = models.Constraint("CHECK(score >= 0 AND score <= 20)", "La note doit être entre 0 et 20.")


class Result(models.Model):
    _name = "ensiasd.result"
    _description = "Note finale"

    student_id = fields.Many2one("res.partner", "Étudiant", required=True, ondelete="cascade")
    module_id = fields.Many2one("ensiasd.module", "Module", required=True, ondelete="cascade")
    cc = fields.Float("Contrôle", compute="_compute_final", store=True)
    exam = fields.Float("Examen", compute="_compute_final", store=True)
    final = fields.Float("Note finale", compute="_compute_final", store=True)
    decision = fields.Selection([("v", "Validé"), ("r", "Rattrapage")], "Décision",
                                compute="_compute_final", store=True)
    grade_ids = fields.Many2many("ensiasd.grade", compute="_compute_grades")

    _one_result = models.Constraint("unique(student_id, module_id)", "Résultat déjà créé.")

    def _compute_grades(self):
        for r in self:
            r.grade_ids = self.env["ensiasd.grade"].search(
                [("student_id", "=", r.student_id.id), ("module_id", "=", r.module_id.id)])

    @api.depends("student_id", "module_id")
    def _compute_final(self):
        """Note finale = 40 % contrôle + 60 % examen."""
        for r in self:
            grades = self.env["ensiasd.grade"].search(
                [("student_id", "=", r.student_id.id), ("module_id", "=", r.module_id.id)])
            cc = grades.filtered(lambda g: g.exam_id.type == "controle").mapped("score")
            ex = grades.filtered(lambda g: g.exam_id.type == "examen").mapped("score")
            r.cc = sum(cc) / len(cc) if cc else 0.0
            r.exam = sum(ex) / len(ex) if ex else 0.0
            complete = bool(cc and ex)
            r.final = round(0.4 * r.cc + 0.6 * r.exam, 2) if complete else 0.0
            r.decision = ("v" if r.final >= 12 else "r") if complete else False

    def action_recompute(self):
        self._compute_final()
        return True


class Schedule(models.Model):
    _name = "ensiasd.schedule"
    _description = "Séance d'emploi du temps"
    _order = "day, start_hour"

    module_id = fields.Many2one("ensiasd.module", "Module", required=True, ondelete="cascade")
    filiere_id = fields.Many2one(related="module_id.filiere_id", store=True, string="Filière")
    teacher_id = fields.Many2one("hr.employee", "Professeur", required=True)
    day = fields.Selection([("1", "Lundi"), ("2", "Mardi"), ("3", "Mercredi"), ("4", "Jeudi"),
                            ("5", "Vendredi"), ("6", "Samedi")], "Jour", required=True)
    start_hour = fields.Float("Début", required=True)
    end_hour = fields.Float("Fin", required=True)
    room = fields.Char("Salle", required=True)

    @api.constrains("day", "start_hour", "end_hour", "room", "teacher_id", "module_id")
    def _check_conflicts(self):
        for s in self:
            if s.end_hour <= s.start_hour:
                raise ValidationError("L'heure de fin doit être après l'heure de début.")
            overlap = [("id", "!=", s.id), ("day", "=", s.day),
                       ("start_hour", "<", s.end_hour), ("end_hour", ">", s.start_hour)]
            if self.search_count(overlap + [("room", "=", s.room)]):
                raise ValidationError(f"Conflit : la salle {s.room} est déjà occupée.")
            if self.search_count(overlap + [("teacher_id", "=", s.teacher_id.id)]):
                raise ValidationError("Conflit : ce professeur a déjà une séance à cette heure.")
            if self.search_count(overlap + [("filiere_id", "=", s.filiere_id.id)]):
                raise ValidationError("Conflit : cette filière a déjà un cours à cette heure.")
