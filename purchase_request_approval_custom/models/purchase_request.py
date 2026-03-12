# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime
import logging
from odoo.exceptions import AccessError, UserError, ValidationError



class PurchaseRequest(models.Model):
    _inherit = "purchase.request"
    _description = "Purchase Approval"


    has_approval = fields.Boolean(compute="_compute_has_approval")
    company_id = fields.Many2one('res.company', 'Company', required=True,
                                 default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', readonly=True)


    has_reject_approval = fields.Boolean(
        compute="_compute_has_reject_approval")

    purchase_history_ids = fields.One2many(
        'purchase.approval.history', 'purchase_id', string="Purchase History", readonly=True)
    reject_reason = fields.Text(string="Reject Reason", copy=False)
    rights_order = fields.Integer(string='Rights order', readonly=True)
    pending_approver = fields.Many2one(
        'purchase.approval.history', string='Current Pending Approver', compute="_compute_has_pending_approval",
        store=True)

    # purchase_approval = fields.Boolean(compute="_compute_purchase_approval")
    po_type = fields.Selection(
        [('service', 'Service'), ('material', 'Material'), ], 'Type')

    select_Approvals = fields.Many2one('purchase.approval', string="Approvals")
    first_approval = fields.Boolean(string="First Approval ", default=False)
    second_approval = fields.Boolean(string="Second Approval ", default=False)
    is_approved = fields.Boolean(string="Approval", default=False, compute="_compute_request_user_approval")
    sale_order_po = fields.Many2one('sale.order', string="Sale Order")

    @api.onchange('date_start')
    def _set_approval(self):
        for rec in self:
            approval = self.env['purchase.approval'].search([('company_name', '=', self.company_id.name)], limit=1)
            rec.select_Approvals = approval.id

    @api.onchange('purchase_history_ids')
    def _compute_has_pending_approval(self):
        self.pending_approver = False
        if self.purchase_history_ids:
            id_lst = []
            for lines in self.purchase_history_ids:
                if lines.status == 'pending':
                    id_lst.append(lines.id)
            if id_lst == []:
                self.pending_approver = False
            else:
                self.pending_approver = id_lst[0]

    # def _compute_purchase_approval(self):
    #     for purchase in self:
    #
    #         approval_lines = self.env['purchase.approval.lines'].search([
    #             ('limit', '<=', purchase.amount_total),
    #         ], limit=1)
    #         if purchase.purchase_history_ids and all(
    #                 [line.status == ('approve') for line in purchase.purchase_history_ids]):
    #             purchase.purchase_approval = False
    #         elif approval_lines:
    #             purchase.purchase_approval = True
    #         else:
    #             purchase.purchase_approval = False

    def _compute_has_approval(self):
        for purchase in self:
            # Default value
            purchase.has_approval = False

            approval_sequence = self.env.company.sequence_approval
            if approval_sequence:
                user_id = self.env['res.users']

                approval_ids = purchase.purchase_history_ids.filtered(lambda x: x.status == 'pending')

                if approval_ids:
                    for approval_id in approval_ids:
                        # Safely get the first user_id
                        user_ids = approval_id.mapped('user_id')
                        user_id = user_ids[0] if user_ids else False

                        is_rejected = any(
                            status == 'reject' for status in purchase.purchase_history_ids.mapped('status'))

                        if is_rejected:
                            purchase.write({'state': 'rejected'})

                        if not is_rejected and purchase.state in ['wait_approval',
                                                                  'partial_approve'] and user_id and user_id.id == self.env.user.id:
                            purchase.has_approval = True
                        else:
                            purchase.has_approval = False

                # Extra check for pending approvals assigned to the current user
                approval_ids = purchase.purchase_history_ids.filtered(
                    lambda x: x.status == 'pending' and x.user_id.id == self.env.user.id
                )
                if approval_ids:
                    for approval_id in approval_ids:
                        is_rejected = any(
                            status == 'reject' for status in purchase.purchase_history_ids.mapped('status'))

                        if not is_rejected and purchase.state in ['wait_approval',
                                                                  'partial_approve'] and approval_id.status == 'pending':
                            purchase.has_approval = True
                        else:
                            purchase.has_approval = False

    def _compute_has_reject_approval(self):
        for purchase in self:
            purchase.has_reject_approval = True
            approval_sequence = self.env.company.sequence_approval
            if approval_sequence:
                user_id = self.env['res.users']
                approval_id = purchase.purchase_history_ids.filtered(
                    lambda x: x.status == 'reject')
                if approval_id:
                    user_id = approval_id.mapped('user_id')[0]
                is_rejected = any(
                    [status == 'reject' for status in purchase.purchase_history_ids.mapped('status')])
                if is_rejected:
                    purchase.has_reject_approval = True
                    purchase.has_approval = True
                else:
                    purchase.has_reject_approval = False
                    purchase.has_approval = False

    def _compute_request_user_approval(self):
        self.is_approved = False
        for rec in self.purchase_history_ids:
            if rec.status == 'pending':
                if rec.user_id.id == self.env.user.id:
                    self.is_approved = True
                break
            else:
                self.is_approved = False

    def action_approval(self):
        for rec in self.purchase_history_ids:
            if rec.user_id == self.env.user:
                if rec.status == 'pending':
                    rec.write({
                        # 'user_id': self.env.user.id,
                        'status': 'approve',
                        'date_done': fields.Datetime.now(),  # Current datetime
                        # 'purchase_id': self.id,  # Ensure this links to the parent record
                    })
                    pending_records =self.purchase_history_ids.filtered(
                        lambda x: x.status == 'pending'
                    )
                    if pending_records:
                        self.activity_schedule(
                            'mail.mail_activity_data_todo',
                            note=f'Please review and approve purchase requisition: {self.name}',
                            user_id=pending_records[0].user_id.id,
                            summary=f'Purchase Requisition Approval - {self.name}'
                        )
                        break
            # Check if all lines have 'status' as 'approve'
        if all(line.status == 'approve' for line in self.purchase_history_ids):
            self.state = 'approved'
            management_group = self.env.ref('purchase_request_approval_custom.group_procurement_management')
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                note=f'Purchase requisition is approved: {self.name}',
                user_id=self.requested_by.id,
                summary=f'Purchase Requisition Approved - {self.name}'
            )
            for user in management_group.users:
                self.activity_schedule(
                    'mail.mail_activity_data_todo',
                    note=f'Purchase requisition is approved: {self.name}',
                    user_id=user.id,
                    summary=f'Purchase Requisition Approved - {self.name}'
                )

    def action_reject_approval(self):
        reject_approval = self.purchase_history_ids.filtered(
            lambda x: x.user_id.id == self.env.user.id and x.status == 'reject')
        reject_approval.write(
            {'status': 'pending'})
        if self.purchase_history_ids and all([line.status == 'approve' for line in self.purchase_history_ids]):
            self.write({'state': 'approval'})
        elif self.purchase_history_ids and [line.status == 'approve' for line in self.purchase_history_ids]:
            self.write({'state': 'partial_approve'})
        elif self.purchase_history_ids and all([line.status == 'pending' for line in self.purchase_history_ids]):
            self.write({'state': 'wait_approval'})

    def button_approve(self):
        # res = super().button_approve()
        pending_approval = self.purchase_history_ids.filtered(
            lambda x: x.status == 'pending')
        record = self.env['purchase.approval.lines'].search([('user_id.name', '=', self.env.user.name)], limit=1)
        if record and len(pending_approval) == 1:
            pending_approval.write(
                {'status': 'approve', 'date_done': datetime.now()})
            self.state = 'approved'
            if self.purchase_history_ids and all([line.status == 'approve' for line in self.purchase_history_ids]):
                self.write({'state': 'approved'})
            elif self.purchase_history_ids and [line.status == 'approve' for line in self.purchase_history_ids]:
                self.write({'state': 'approved'})
        else:
            raise UserError('You don not have Approval Rights')

        # return res

    def too_approve(self):

        data = []
        sequence = self.env['ir.sequence'].search(
            [('code', '=', 'purchase.requisition'), ('company_id', '=', self.company_id.id)], limit=1)
        if sequence and not self.name:
            self.name = sequence.prefix + str(sequence.number_next_actual)
            self.origin = sequence.prefix + str(sequence.number_next_actual)
            sequence.number_next_actual = sequence.number_increment + sequence.number_next_actual
        # else:
        #     raise ValidationError("Kindly Check your configurations!")
        # ----------------------------------------------------------------------
        search_approval_id = self.env['purchase.approval'].search(
            [('id', '=', self.select_Approvals.id)])
        record = self.env['purchase.approval.lines'].search([('user_id.name', '=', self.env.user.name)])
        if record:
            self.first_approval = True

        if search_approval_id:
            for appr_line in search_approval_id:
                approval_lines = self.env['purchase.approval.lines'].search(
                    [('approval_id', '=', appr_line.id), ])

                if approval_lines:
                    # Create activities for all users in approval lines
                    for approval_line in approval_lines:
                        if approval_line.rights_order == 1:  # <-- This is the key filter
                            self.activity_schedule(
                                'mail.mail_activity_data_todo',
                                note=f'Please review and approve purchase requisition: {self.name}',
                                user_id=approval_line.user_id.id,
                                summary=f'Purchase Requisition Approval - {self.name}'
                            )

                    for k in approval_lines:
                        data.append((0, 0, {'user_id': k.user_id.id, 'rights_order': k.rights_order,
                                            'is_approved': k.is_approved}))
                    self.purchase_history_ids = data
                    self.write({'state': 'wait_approval'})
                else:
                    self.write({'state': 'draft'})

    def check_for_approvals(self):
        recs = self.purchase_history_ids
        pending_approval = self.purchase_history_ids.filtered(
            lambda x: x.status == 'pending' or x.status == 'approve')

        self.is_approved = False
        if recs:
            for rec in recs:
                for i in range(1, len(pending_approval) + 1):
                    if rec.rights_order == i and (rec.user_id.name == self.env.user.name):
                        if rec.status == 'pending' and self.state in ['wait_approval', 'partial_approve']:
                            self.is_approved = True

                        elif rec.status in ['reject', 'approve']:
                            self.is_approved = False
                        break
        else:
            self.is_approved = False

    # def check_for_first_approval(self):
    #     recs = self.env['purchase.approval.lines'].search([('user_id.name', '=', self.env.user.name)])
    #
    #     for record in self:
    #         if recs:
    #             has_first_approval_right = False
    #             has_second_approval_right = False
    #             for rec in recs:
    #                 if rec.rights_order == 1 and not record.second_approval:
    #                     has_first_approval_right = True
    #                 if rec.rights_order == 2 and has_first_approval_right:
    #                     has_second_approval_right = True
    #             if has_first_approval_right:
    #                 record.first_approval = True
    #                 if has_first_approval_right and has_second_approval_right:
    #                     record.first_approval = True
    #             else:
    #                 record.first_approval = False
    #
    #             if record.state == 'partial_approve':
    #                 record.first_approval = True
    #         else:
    #             record.first_approval = False
    #
    # def check_for_second_approval(self):
    #     recs = self.env['purchase.approval.lines'].search([('user_id.name', '=', self.env.user.name)])
    #
    #     for record in self:
    #         if recs:
    #
    #             for rec in recs:
    #                 if rec.rights_order == 2 and record.state == 'partial_approve':
    #                     record.second_approval = True
    #                 else:
    #                     record.second_approval = False
    #         else:
    #             record.second_approval = False

    # def button_confirm(self):
    #     res = super().button_done()
    #     for order in self:
    #         if order.state not in ['draft', 'sent', 'approval', 'wait_approval', 'partial_approve', 'purchase',
    #                                'approved']:
    #             continue
    #         order._add_supplier_to_product()
    #         # Deal with double validation process
    #         if order._approval_allowed():
    #             self.state = 'purchase'
    #             # order.button_approve()
    #         else:
    #             order.write({'state': 'to approve'})
    #         if order.partner_id not in order.message_partner_ids:
    #             order.message_subscribe([order.partner_id.id])
    #     return res


class PurchaseApprovalsHistory(models.Model):
    _name = "purchase.approval.history"
    _description = "Approval History"

    purchase_id = fields.Many2one('purchase.request', string="Purchase Request")
    user_id = fields.Many2one('res.users', string="Approver")
    rights_order = fields.Integer(string='Rights order', readonly=True)
    status = fields.Selection([
        ('pending', 'Pending'),
        ('approve', 'Approved'),
        ('reject', 'Rejected')], default='pending', copy=False, string="Status")
    date_done = fields.Datetime(string="Date")
    is_approved = fields.Boolean(default=False)

    def name_get(self):
        result = []
        for rec in self:
            result.append((rec.id, rec.user_id.name))

        return result

    def action_approve_all(self):
        a = self.user_id
        print("a", a)


