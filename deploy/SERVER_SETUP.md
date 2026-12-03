# Standalone Client Server Deployment Guide (Option 1)

This guide sets up **Suryasakti Solar ERP** on its own dedicated server and database per client.  
Each client gets their own `Company`, `Employee`, `Customer`, `Item`, `Warehouse`, GST settings, and `Solar Project` records with zero cross-app or cross-client data sharing.

## Stack Installed Per Client Server
- `frappe` (`version-16`)
- `erpnext` (`version-16`) — Accounting, Stock Ledger, Purchasing, Selling, CRM, Assets/Employees
- `india_compliance` (`version-16`) — GST & e-Waybill integration
- `suryasakti_solar` (`version-16` from `https://github.com/ishapragyan/suryashaktisolar.git`)
- *(Optional)* `hrms` if the client also wants full payroll/attendance/leave management

---

## Method A: Ubuntu 24.04 VPS (Bench Production Install)

### 1. Server Prerequisites (run on the remote Ubuntu server)
Install Python 3.12+/3.14, MariaDB, Redis, Node.js 20+, Yarn, wkhtmltopdf, Nginx, Supervisor, and `frappe-bench`:
```bash
sudo apt update && sudo apt install -y git python3-dev python3-pip python3-venv \
  software-properties-common mariadb-server mariadb-client redis-server \
  xvfb libfontconfig wkhtmltopdf nginx supervisor curl
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
sudo npm install -g yarn
pip3 install --user frappe-bench
```

Configure MariaDB character set (`utf8mb4`) in `/etc/mysql/mariadb.conf.d/50-server.cnf` and run `sudo mysql_secure_installation`.

### 2. Run the Standalone Provisioning Script
```bash
git clone -b version-16 https://github.com/ishapragyan/suryashaktisolar.git /tmp/suryasakti_solar
chmod +x /tmp/suryasakti_solar/deploy/install_client_server.sh
ADMIN_PASSWORD="ChangeMeStrong!" DB_ROOT_PASSWORD="YourMariaDbRootPassword" \
  /tmp/suryasakti_solar/deploy/install_client_server.sh erp.clientdomain.com /opt/frappe/suryasakti-bench
```

### 3. Enable Production Services & HTTPS
```bash
cd /opt/frappe/suryasakti-bench
sudo bench setup production "$USER"
sudo certbot --nginx -d erp.clientdomain.com
```

### 4. First-Time Client Setup
1. Log in as `Administrator` and complete the **Setup Wizard** with the client's own `Company`, fiscal year, and currency.
2. Run `bench --site erp.clientdomain.com migrate` (provisions `Main Warehouse - <ABBR>`, `Project Warehouse - <ABBR>`, Solar Item Groups, Custom Fields, and 15 Suryasakti Role Permissions for that Company).
3. *(Optional staging/demo only)* Seed sample solar data:
   ```bash
   bench --site erp.clientdomain.com execute suryasakti_solar.setup.demo_data.seed_demo_data
   ```

---

## Method B: Docker (`frappe_docker`)
Use `deploy/apps.json` when building a custom `frappe_docker` image:
```bash
export APPS_JSON_BASE64=$(base64 -w 0 deploy/apps.json)
```
Pass `APPS_JSON_BASE64` as the build arg to `frappe_docker`'s `Containerfile`, then create one isolated site per client container stack.
