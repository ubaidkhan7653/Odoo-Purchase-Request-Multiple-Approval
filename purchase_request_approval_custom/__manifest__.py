# -*- coding: utf-8 -*-
# Part of Softhealer Technologies.
{
    "name": "Purchase Request Multiple Approvals",
    'summary': "Based on define approval rules, purchase request dynamic approvals are created and You can also define sequence of user to approve from that approvals list",
    'description': "Based on define approval rules, purchase request dynamic approvals are created and You can also define sequence of user to approve from that approvals list",

    "author": "Ubaid Ur Rehman || Leader's Corporate",
    "developer": "Ubaid Ur Rehman || Leader's Corporate",
    "category": "",

    "license": "OPL-1",

    "version": "15.0.1",

    "depends": ['base', 'purchase_request', 'account'],
    # ,'account_budget'

    "data": [
        'security/ir.model.access.csv',
        'security/procurement_group.xml',
        'views/purchase_approval_view.xml',
        'views/purchase_request_view.xml',
    ],

    'images': ['static/description/banner.png'],
    "auto_install": False,
    "application": True,
    "installable": True,

}
