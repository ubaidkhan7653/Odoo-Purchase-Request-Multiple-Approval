# Purchase Request Multiple Approval (Odoo)

## Overview

This module adds a **multiple approval system** for Purchase Requests in Odoo.
It allows companies to define **multiple approvers** before confirming a purchase request.

The request will only be approved when **all required users approve it**.

---

## Features

* Multiple approval levels for purchase requests
* Assign multiple approvers
* Track approval status
* Prevent confirmation before approval
* Easy configuration from settings

---

## Module Structure

```
purchase_request_approval_custom
│
├── models
│   ├── purchase_request.py
│   ├── purchase_approval.py
│   └── res_config_setting.py
│
├── views
│   ├── purchase_request_view.xml
│   └── purchase_approval_view.xml
│
├── security
│   ├── ir.model.access.csv
│   └── procurement_group.xml
│
├── static
│   └── description
│       ├── icon.png
│       └── banner.png
│
└── __manifest__.py
```

---

## How It Works

1. User creates a **Purchase Request**
2. System assigns **approvers**
3. Each approver approves the request
4. When all approvals are completed, the request becomes **approved**

---

## Installation

1. Copy the module to the **custom addons** folder
2. Restart Odoo server
3. Update the Apps list
4. Install the module

---

## Requirements

* Odoo 17 / Odoo 18
* Purchase module installed

---

## Author

Ubaid Ur Rehman
