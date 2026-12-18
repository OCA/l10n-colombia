# Copyright 2025 IKU Solutions - Yan Chirino <yan.chirino@iku.solutions>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ResponsibilityType(models.Model):
    _name = "l10n_co.responsibility.type"
    _description = "Responsabilidad fiscal - Régimen fiscal"
    _rec_name = "name"
    _rec_names_search = ("code", "name")

    name = fields.Char(string="Referencia")
    active = fields.Boolean(string="Activo", default=True)
    code = fields.Char(string="Codigo")

    @api.depends("code", "name")
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.code} {record.name}"
