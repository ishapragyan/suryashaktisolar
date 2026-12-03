### Suryasakti Solar

Complete integrated ERP system for Suryasakti Solar (Frappe / ERPNext v16 + India Compliance).

### Standalone Client Installation (Recommended)

Each client deployment should run on its own dedicated server or isolated Frappe site (see [deploy/SERVER_SETUP.md](deploy/SERVER_SETUP.md)).

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app --branch version-16 erpnext
bench get-app --branch version-16 https://github.com/resilient-tech/india-compliance.git
bench get-app --branch version-16 https://github.com/ishapragyan/suryashaktisolar.git

bench new-site your-client-site.com
bench --site your-client-site.com install-app erpnext
bench --site your-client-site.com install-app india_compliance
bench --site your-client-site.com install-app suryasakti_solar
bench build --app suryasakti_solar
```

Or run the automated provisioning script on a prepared server:
```bash
./deploy/install_client_server.sh your-client-site.com
```

### Automated Tests

```bash
bench --site your-client-site.com run-tests --app suryasakti_solar
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/suryasakti_solar
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mit
