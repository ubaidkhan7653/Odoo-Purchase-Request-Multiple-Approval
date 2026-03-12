# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError


class PurchaseApproval(models.Model):
    _name = "purchase.approval"
    _description = "Purchase Approval"
    _rec_name = 'name_Approval'

    document_type = fields.Selection(
        [('purchase', 'Purchase Request')], string='Document Type', required=True)
    approval_line_ids = fields.One2many(
        'purchase.approval.lines', 'approval_id', string="Approval Line")
    # custom field
    custom_vendor = fields.Many2one('res.partner', string="Vendor")
    new_po_type = fields.Selection(
        [('service', 'Service'), ('rent', 'Rent'), ], 'Type')
    name_Approval = fields.Char(string="Name")
    company_name = fields.Many2one('res.company', "Company", required=True)
    department = fields.Many2one('hr.department', string='Department')

    @api.onchange('company_name')
    def _onchange_company_name(self):
        if self.company_name:
            return {
                'domain': {
                    'department': [('company_id', '=', self.company_name.id)]
                }
            }
        else:
            return {
                'domain': {
                    'department': []
                }
            }

    def name_get(self):
        result = []
        for rec in self:
            result.append((rec.id, rec.name_Approval))
        return result


class PurchaseApprovalLines(models.Model):
    _name = "purchase.approval.lines"
    _description = 'Purchase Approval Lines'

    approval_id = fields.Many2one("purchase.approval")
    user_id = fields.Many2one("res.users", string="Approver",  required=True)
    limit = fields.Float(string="Limit")
    rights_order = fields.Integer(string='Rights order')
    is_approved = fields.Boolean(default=False)

    @api.model
    def create(self, vals):
        approval_id = vals.get('approval_id')
        user_id = vals.get('user_id')

        existing_right = self.search([('approval_id', '=', approval_id), ('user_id', '=', user_id)], limit=1)

        if existing_right:
            raise ValidationError("This user already has rights for this approval!")

        max_rights_order = self.search_count([('approval_id', '=', approval_id)])
        vals['rights_order'] = max_rights_order + 1

        return super(PurchaseApprovalLines, self).create(vals)
