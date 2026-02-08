"""DEPRECATED: Order state endpoints moved to protected routers.

- mark_ready → protected/kitchen.py  (POST /{order_id}/mark-ready)
- deliver    → protected/orders.py   (POST /{order_id}/deliver)
- request-bill → protected/orders.py (POST /{order_id}/request-bill)
- complete   → protected/kitchen.py  (POST /{order_id}/complete)

This file is kept for reference only. Do not import or register this router.
"""
