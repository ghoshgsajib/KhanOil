# KhanOil Project System Overview

## 1) Functional requirements

### User and role management
- User signup and secure login with Django authentication.
- Role-based access for admin, dealer, and seller.
- Profile data includes phone, address, division, district, area, and date of birth.
- Admin dashboards and role-specific landing pages.

### Dealer management
- Dealer registration with business information, license details, and status tracking.
- Dealer approval, rejection, and inactive flows.
- Dealer photo and document support.
- Dealer-specific product requests and shop assignments.

### Sales and seller management
- Sellers are mapped to sales officers and assigned shops.
- Seller can create and manage orders for their shops and dealers.
- Orders are linked to a sales officer, dealer, and shop.

### Product and catalog management
- Products are grouped into product types and package sizes.
- Product packages define carton size, pricing, and minimum carton quantities.
- Product catalog is available to authorized users through API endpoints.

### Order and cart flow
- Order creation with number, item list, payment status, and due balance.
- Order status lifecycle: pending, confirmed, processing, loaded, delivered, and cancelled.
- Order items calculate total price automatically from carton quantity and unit price.
- Due amount calculation is exposed as a derived property.

### Stock and warehouse management
- Warehouses store stock entries by product package.
- Stock entries track quantity and dealer linkage.
- Stock transactions record stock in, stock out, and adjustments.

### Production and reporting
- Production batches are tracked for manufacturing workflow.
- Sales and stock reports are stored in dedicated report models.
- Reports help support operational monitoring and decision-making.

### Notifications and API layer
- Notifications model supports inventory and workflow alerts.
- REST API endpoints expose system data with authentication and permission checks.
- Token-based authentication is enabled for API access.

## 2) Non-functional requirements

### Security
- Django authentication and permission-based API controls.
- Role-level access restrictions for admin, seller, and dealer operations.
- Use of CSRF protection and secure session handling in the Django framework.

### Performance
- Lightweight SQLite database is suitable for local and mid-scale deployment.
- API endpoints are optimized for read-only catalog queries and filtered result sets.
- Query scope is restricted to authorized data for each user.

### Reliability
- All models and relationships are defined in Django ORM and backed by migrations.
- Default values and status choices reduce invalid state transitions.
- Database backups can be restored without re-building the application from scratch.

### Usability
- Role-specific dashboards and simplified navigation flows.
- Consistent naming and status labels improve operational understanding.
- Standard Django admin interface exposes configuration and records for management.

### Maintainability
- Project is organized into modular apps: accounts, dealers, sales_officers, products, orders, stock, production, notifications, and reports.
- Model, serializer, view, and URL separation keeps the system easy to extend.
- Backup and restore procedures are documented for operational continuity.

### Compatibility
- Built with Django and Python, making it portable across standard local development environments.
- SQLite is convenient for quick deployment and local data management.
- Media and static folders are supported for uploaded files and frontend assets.

## 3) Database structure summary

### Primary applications and key entities
- accounts.Profile
  - Links a Django user to a role and profile details.
- dealers.Dealer
  - Business dealer details and approval status.
- dealers.ProductRequest
  - Dealer and sales officer request for specific product package quantities.
- sales_officers.SalesOfficer
  - Sales representation and assigned shops.
- orders.Shop
  - Shop details tied to a sales officer and dealer.
- orders.Order
  - Main order record with order number, totals, payment status, and delivery info.
- orders.OrderItem
  - Product package, carton count, pricing, and computed total price.
- products.Product
  - Product master data and type.
- products.ProductPackage
  - Product package and carton pricing details.
- stock.Warehouse
  - Warehouse or storage location.
- stock.StockEntry
  - Inventory quantity stored for a product package and warehouse.
- stock.StockTransaction
  - Log of stock movement types and quantity changes.
- production.ProductionBatch
  - Production batch and output tracking.
- notifications.Notification
  - Operational notifications.
- reports.SalesReport and reports.StockReport
  - Summary reports for sales and inventory analysis.

### Relationship highlights
- One user has one profile.
- One dealer has many product requests and shops.
- One sales officer has many shops and orders.
- One shop has many orders.
- One order has many order items.
- One product has many packages.
- One warehouse has many stock entries.
- One stock entry has many stock transactions.

## 4) Backup and restore procedure

### Create backup
1. Open a terminal in the project root.
2. Run:

```bash
python scripts/project_backup.py
```

3. A timestamped backup will be created under the backups folder.

### Restore backup
1. Open a terminal in the project root.
2. Run:

```bash
python scripts/project_backup.py --restore backups/project_backup_YYYYMMDD_HHMMSS
```

3. The script restores the SQLite database and project media/static files back to their original locations.

## 5) Current project status
- Django system checks pass.
- Database migrations are in sync.
- Project is ready for local development and operational backup/restore.
