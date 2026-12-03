import frappe
from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_invoice, make_purchase_receipt
from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note, make_sales_invoice
from frappe import _
from frappe.utils import add_days, flt, nowdate

from suryasakti_solar.setup.defaults import get_company_context
from suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill import (
	generate_ewaybill_record,
	make_solar_eway_bill_from_delivery_note,
	update_ewaybill_lifecycle,
	validate_ewaybill_record,
)
from suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation import (
	make_commissioning,
	make_handover,
	make_quality_inspection,
)
from suryasakti_solar.suryasakti_solar.doctype.solar_service_visit.solar_service_visit import (
	create_parts_stock_entry,
)
from suryasakti_solar.suryasakti_solar.doctype.solar_site_survey.solar_site_survey import (
	make_quotation_from_survey,
)


def _get_or_create(doctype, filters, values):
	existing = frappe.db.get_value(doctype, filters, "name")
	if existing:
		return frappe.get_doc(doctype, existing), False
	doc = frappe.get_doc({"doctype": doctype, **values})
	doc.insert()
	return doc, True


@frappe.whitelist()
def seed_demo_data(company=None):
	"""Idempotently seed demo solar records for the resolved company."""
	frappe.only_for(("System Manager", "ERP Administrator"))
	ctx = get_company_context(company=company)
	company = ctx.company
	wh = ctx.warehouse
	employees = frappe.get_all("Employee", filters={"status": "Active"}, pluck="name", limit=3)
	emp_1 = employees[0] if employees else None
	emp_2 = employees[1] if len(employees) > 1 else emp_1

	# 1. Solar Demo Items
	items_spec = [
		("DEMO-SP-550W", "Demo Suryasakti 550W Mono PERC Panel", "Solar Panels", "85414012", 14500, 19500),
		("DEMO-INV-10KW", "Demo Suryasakti 10kW On-Grid Inverter", "Solar Inverters", "85044090", 62000, 85000),
		("DEMO-INV-5KW", "Demo Suryasakti 5kW Hybrid Inverter", "Solar Inverters", "85044090", 44000, 60000),
		("DEMO-BAT-5KWH", "Demo 5kWh LiFePO4 Solar Battery", "Solar Batteries", "85044090", 58000, 78000),
		("DEMO-STR-AL", "Demo Aluminium Mounting Structure Set", "Mounting Structures", "73089090", 3200, 4800),
		("DEMO-CAB-DC4", "Demo 4sqmm UV DC Cable Roll", "DC Cables", "85444999", 4200, 5900),
	]
	for code, name, group, hsn, val_rate, std_rate in items_spec:
		_get_or_create(
			"Item",
			{"item_code": code},
			{
				"item_code": code,
				"item_name": name,
				"item_group": group,
				"solar_category": group,
				"solar_manufacturer": "Suryasakti Solar (DEMO)",
				"stock_uom": "Nos",
				"gst_hsn_code": hsn,
				"is_stock_item": 1,
				"default_warehouse": wh,
				"valuation_rate": val_rate,
				"standard_rate": std_rate,
			},
		)

	# 2. Demo Suppliers
	sup1, _created = _get_or_create(
		"Supplier",
		{"supplier_name": "DEMO - Helios PV Modules India"},
		{
			"supplier_name": "DEMO - Helios PV Modules India",
			"supplier_group": ctx.supplier_group,
			"supplier_category": "Panel Manufacturer",
			"vendor_status": "Active",
			"products_supplied": "Mono PERC Solar PV Modules (Demo Vendor)",
		},
	)
	sup2, _created = _get_or_create(
		"Supplier",
		{"supplier_name": "DEMO - VoltGrid Power Electronics"},
		{
			"supplier_name": "DEMO - VoltGrid Power Electronics",
			"supplier_group": ctx.supplier_group,
			"supplier_category": "Inverter & Battery Supplier",
			"vendor_status": "Active",
			"products_supplied": "Solar Inverters & LiFePO4 Batteries (Demo Vendor)",
		},
	)

	# 3. Demo Leads, Customers & Addresses
	leads_spec = [
		("Vikramaditya", "DEMO - Vikramaditya Textiles Pvt Ltd", "9000001101", "demo.vikram@example.com", "Commercial", "On-Grid", 50.0, "Pune", "Converted", "High"),
		("Apex", "DEMO - Apex Cold Storage", "9000001102", "demo.apex@example.com", "Industrial", "On-Grid", 25.0, "Ahmedabad", "Converted", "High"),
		("Deshmukh", "DEMO - Deshmukh Residence", "9000001103", "demo.deshmukh@example.com", "Residential", "Hybrid", 5.0, "Pune", "Survey Completed", "Medium"),
		("Sunrise", "DEMO - Sunrise Public School", "9000001104", "demo.sunrise@example.com", "Institutional", "On-Grid", 20.0, "Jaipur", "Site Survey Required", "High"),
		("Kisan", "DEMO - Kisan Agro Farms", "9000001105", "demo.kisan@example.com", "Agricultural", "Solar Water Pump", 10.0, "Nashik", "New", "Medium"),
	]
	lead_docs = {}
	for fname, cname, mob, email, cat, req, kw, city, stage, prio in leads_spec:
		lead_doc, _created = _get_or_create(
			"Lead",
			{"email_id": email},
			{
				"first_name": fname,
				"company_name": cname,
				"mobile_no": mob,
				"email_id": email,
				"customer_category": cat,
				"solar_requirement": req,
				"estimated_capacity_kw": kw,
				"site_location": city,
				"city": city,
				"solar_stage": stage,
				"lead_priority": prio,
				"expected_closing_date": add_days(nowdate(), 20),
			},
		)
		lead_docs[cname] = lead_doc

	cust1, _created = _get_or_create(
		"Customer",
		{"customer_name": "DEMO - Vikramaditya Textiles Pvt Ltd"},
		{
			"customer_name": "DEMO - Vikramaditya Textiles Pvt Ltd",
			"customer_group": ctx.customer_group,
			"territory": ctx.territory,
			"lead_name": lead_docs["DEMO - Vikramaditya Textiles Pvt Ltd"].name,
			"mobile_no": "9000001101",
			"email_id": "demo.vikram@example.com",
		},
	)
	cust2, _created = _get_or_create(
		"Customer",
		{"customer_name": "DEMO - Apex Cold Storage"},
		{
			"customer_name": "DEMO - Apex Cold Storage",
			"customer_group": ctx.customer_group,
			"territory": ctx.territory,
			"lead_name": lead_docs["DEMO - Apex Cold Storage"].name,
			"mobile_no": "9000001102",
			"email_id": "demo.apex@example.com",
		},
	)

	addr1, _created = _get_or_create(
		"Address",
		{"address_title": "DEMO - Vikramaditya Pune Plant"},
		{
			"address_title": "DEMO - Vikramaditya Pune Plant",
			"address_type": "Shipping",
			"address_line1": "Plot 42, Chakan MIDC Phase II (Demo Address)",
			"city": "Pune",
			"state": "Maharashtra",
			"pincode": "410501",
			"country": "India",
			"links": [{"link_doctype": "Customer", "link_name": cust1.name}],
		},
	)
	addr2, _created = _get_or_create(
		"Address",
		{"address_title": "DEMO - Apex Ahmedabad Hub"},
		{
			"address_title": "DEMO - Apex Ahmedabad Hub",
			"address_type": "Shipping",
			"address_line1": "Survey 18, Sanand Industrial Estate (Demo Address)",
			"city": "Ahmedabad",
			"state": "Gujarat",
			"pincode": "382110",
			"country": "India",
			"links": [{"link_doctype": "Customer", "link_name": cust2.name}],
		},
	)

	# 4. Initial Warehouse Stock Receipt (idempotent check via Bin)
	if flt(frappe.db.get_value("Bin", {"item_code": "DEMO-SP-550W", "warehouse": wh}, "actual_qty")) < 50:
		se = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": company,
				"posting_date": nowdate(),
				"remarks": "DEMO opening solar inventory seed",
				"items": [
					{"item_code": "DEMO-SP-550W", "qty": 200, "t_warehouse": wh, "basic_rate": 14500},
					{"item_code": "DEMO-INV-10KW", "qty": 10, "t_warehouse": wh, "basic_rate": 62000},
					{"item_code": "DEMO-INV-5KW", "qty": 8, "t_warehouse": wh, "basic_rate": 44000},
					{"item_code": "DEMO-BAT-5KWH", "qty": 12, "t_warehouse": wh, "basic_rate": 58000},
					{"item_code": "DEMO-STR-AL", "qty": 40, "t_warehouse": wh, "basic_rate": 3200},
					{"item_code": "DEMO-CAB-DC4", "qty": 30, "t_warehouse": wh, "basic_rate": 4200},
				],
			}
		).insert()
		se.submit()

	# 5. Surveys for Deshmukh (Approved), Sunrise (Scheduled), and PROJ-0002 (Approved)
	_get_or_create(
		"Solar Site Survey",
		{"lead": lead_docs["DEMO - Deshmukh Residence"].name},
		{
			"lead": lead_docs["DEMO - Deshmukh Residence"].name,
			"survey_date": nowdate(),
			"surveyor": emp_1,
			"survey_status": "Approved",
			"roof_type": "RCC Flat Roof",
			"available_roof_area": 650,
			"roof_condition": "Good",
			"shadow_analysis": "Shadow Free",
			"recommended_capacity_kw": 5.0,
			"recommended_system_type": "Hybrid",
			"connection_type": "Single Phase",
			"site_location": "Pune",
		},
	)
	_get_or_create(
		"Solar Site Survey",
		{"lead": lead_docs["DEMO - Sunrise Public School"].name},
		{
			"lead": lead_docs["DEMO - Sunrise Public School"].name,
			"survey_date": add_days(nowdate(), 2),
			"surveyor": emp_2,
			"survey_status": "Scheduled",
			"roof_type": "RCC Flat Roof",
			"available_roof_area": 2400,
			"recommended_capacity_kw": 20.0,
			"recommended_system_type": "On-Grid",
			"site_location": "Jaipur",
		},
	)

	# 6. Create & connect first Solar Project to complete mid-flight demo lifecycle
	existing_p1_name = frappe.db.get_value(
		"Solar Project", {"legacy_erpnext_project": "PROJ-0002"}, "name"
	) or frappe.db.get_value("Solar Project", {"project_name": "DEMO - Vikramaditya Textiles 50kW"}, "name")
	if existing_p1_name:
		solar_p1 = frappe.get_doc("Solar Project", existing_p1_name)
	else:
		solar_p1 = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "DEMO - Vikramaditya Textiles 50kW",
				"company": company,
				"customer": cust1.name,
				"system_capacity_kw": 50.0,
				"project_manager": emp_1,
				"site_address": addr1.name,
				"project_location": "Pune",
				"solar_project_stage": "Installation In Progress",
				"status": "Open",
				"expected_start_date": add_days(nowdate(), -10),
				"expected_end_date": add_days(nowdate(), 15),
			}
		).insert()

	survey_p2, _created = _get_or_create(
		"Solar Site Survey",
		{"project": solar_p1.name, "customer": cust1.name},
		{
			"lead": lead_docs["DEMO - Vikramaditya Textiles Pvt Ltd"].name,
			"customer": cust1.name,
			"project": solar_p1.name,
			"site_address": addr1.name,
			"site_location": "Pune MIDC (Demo Site)",
			"survey_date": add_days(nowdate(), -15),
			"surveyor": emp_1,
			"survey_status": "Approved",
			"roof_type": "Metal Sheet / Tin Shed",
			"available_roof_area": 5500,
			"roof_condition": "Good",
			"shadow_analysis": "Shadow Free",
			"recommended_capacity_kw": 50.0,
			"recommended_system_type": "On-Grid",
			"connection_type": "HT Connection",
		},
	)

	if not frappe.db.exists("Sales Order", {"solar_project": solar_p1.name, "docstatus": 1}):
		q_dict = make_quotation_from_survey(survey_p2.name)
		q = frappe.get_doc(q_dict)
		q.company = company
		q.transaction_date = add_days(nowdate(), -12)
		q.valid_till = add_days(nowdate(), 18)
		q.installation_charges = 85000
		q.warranty_terms = "25 Years Performance Warranty on Panels; 5 Years Inverter Warranty (DEMO)."
		q.set("items", [
			{"item_code": "DEMO-SP-550W", "qty": 90, "rate": 19500},
			{"item_code": "DEMO-INV-10KW", "qty": 5, "rate": 85000},
			{"item_code": "DEMO-STR-AL", "qty": 15, "rate": 4800},
			{"item_code": "DEMO-CAB-DC4", "qty": 10, "rate": 5900},
		])
		q.insert()
		q.submit()

		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": cust1.name,
				"company": company,
				"solar_project": solar_p1.name,
				"transaction_date": add_days(nowdate(), -10),
				"delivery_date": add_days(nowdate(), 5),
				"shipping_address_name": addr1.name,
				"items": [
					{"item_code": item.item_code, "qty": item.qty, "rate": item.rate, "warehouse": wh, "prevdoc_docname": q.name}
					for item in q.items
				],
			}
		).insert()
		so.submit()

		frappe.db.set_value(
			"Solar Project",
			solar_p1.name,
			{
				"customer": cust1.name,
				"sales_order": so.name,
				"quotation": q.name,
				"solar_site_survey": survey_p2.name,
				"system_capacity_kw": 50.0,
				"project_manager": emp_1,
				"site_address": addr1.name,
				"solar_project_stage": "Installation In Progress",
				"expected_start_date": add_days(nowdate(), -10),
				"expected_end_date": add_days(nowdate(), 15),
				"estimated_costing": so.base_grand_total,
			},
		)

		# Material Planning for first Solar Project (includes an item with shortage + open PO!)
		mrp = frappe.get_doc(
			{
				"doctype": "Solar Material Requirement",
				"project": solar_p1.name,
				"sales_order": so.name,
				"warehouse": wh,
				"required_by_date": add_days(nowdate(), 2),
				"items": [
					{"item_code": "DEMO-SP-550W", "required_qty": 90},
					{"item_code": "DEMO-INV-10KW", "required_qty": 5},
					{"item_code": "DEMO-STR-AL", "required_qty": 15},
				],
			}
		).insert()

		# Open PO for additional panels (shows in Pending Purchase Orders KPI!)
		po_open = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"supplier": sup1.name,
				"company": company,
				"solar_project": solar_p1.name,
				"transaction_date": add_days(nowdate(), -4),
				"schedule_date": add_days(nowdate(), 4),
				"items": [{"item_code": "DEMO-SP-550W", "qty": 30, "rate": 14500, "warehouse": wh, "solar_project": solar_p1.name}],
			}
		).insert()
		po_open.submit()

		# Purchase Invoice for structure & cabling
		po_paid = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"supplier": sup2.name,
				"company": company,
				"solar_project": solar_p1.name,
				"transaction_date": add_days(nowdate(), -8),
				"schedule_date": add_days(nowdate(), -2),
				"items": [{"item_code": "DEMO-INV-10KW", "qty": 5, "rate": 62000, "warehouse": wh, "solar_project": solar_p1.name}],
			}
		).insert()
		po_paid.submit()
		pr_paid = make_purchase_receipt(po_paid.name)
		pr_paid.solar_project = solar_p1.name
		pr_paid.insert()
		pr_paid.submit()
		pi_paid = make_purchase_invoice(po_paid.name)
		pi_paid.solar_project = solar_p1.name
		pi_paid.insert()
		pi_paid.submit()

		# Delivery Note + Demo Simulated E-Way Bill (In Transit)
		dn = make_delivery_note(so.name)
		dn.solar_project = solar_p1.name
		dn.insert()
		dn.submit()

		ewb_res = make_solar_eway_bill_from_delivery_note(dn.name)
		ewb = frappe.get_doc("Solar E-Way Bill", ewb_res["solar_eway_bill"])
		ewb.place_of_supply = "27-Maharashtra"
		ewb.vehicle_no = "MH14DX2026"
		ewb.distance_km = 38
		ewb.transporter_name = "DEMO Roadlines"
		ewb.save()
		validate_ewaybill_record(ewb.name)
		generate_ewaybill_record(ewb.name, allow_demo_mode=1)
		update_ewaybill_lifecycle(ewb.name, "in_transit")

		# Sales Invoice + Partial Payment (leaves real outstanding balance!)
		si = make_sales_invoice(so.name)
		si.solar_project = solar_p1.name
		si.insert()
		si.submit()
		pe = get_payment_entry("Sales Invoice", si.name, bank_account=ctx.cash_account)
		partial = round(flt(si.grand_total) * 0.6, 2)
		pe.paid_amount = partial
		pe.received_amount = partial
		pe.references[0].allocated_amount = partial
		pe.reference_no = "DEMO-ADV-002"
		pe.reference_date = nowdate()
		pe.insert()
		pe.submit()

		# Installation at 50% checklist
		inst = frappe.get_doc(
			{
				"doctype": "Solar Installation",
				"project": solar_p1.name,
				"team_leader": emp_2,
				"assigned_technicians": "Dev Mishra, Neel Joshi (Demo)",
				"installation_date": add_days(nowdate(), -3),
				"planned_completion": add_days(nowdate(), 7),
				"stage": "Solar panel installation",
			}
		).insert()
		for row in inst.checklist[:5]:
			row.status = "Completed"
		inst.save()

		mrp.reload()
		mrp.save()

	# 7. Second Completed Project: DEMO - Apex Cold Storage 25kW
	if not frappe.db.exists("Solar Project", {"project_name": "DEMO - Apex Cold Storage 25kW"}):
		p_apex = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "DEMO - Apex Cold Storage 25kW",
				"company": company,
				"customer": cust2.name,
				"system_capacity_kw": 25.0,
				"project_manager": emp_1,
				"site_address": addr2.name,
				"project_location": "Ahmedabad",
				"solar_project_stage": "Planning",
				"expected_start_date": add_days(nowdate(), -30),
				"expected_end_date": add_days(nowdate(), -2),
			}
		).insert()

		so2 = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": cust2.name,
				"company": company,
				"solar_project": p_apex.name,
				"transaction_date": add_days(nowdate(), -28),
				"delivery_date": add_days(nowdate(), -15),
				"shipping_address_name": addr2.name,
				"items": [
					{"item_code": "DEMO-SP-550W", "qty": 45, "rate": 19500, "warehouse": wh},
					{"item_code": "DEMO-INV-10KW", "qty": 2, "rate": 85000, "warehouse": wh},
				],
			}
		).insert()
		so2.submit()
		frappe.db.set_value("Solar Project", p_apex.name, {"sales_order": so2.name, "estimated_costing": so2.base_grand_total})

		dn2 = make_delivery_note(so2.name)
		dn2.solar_project = p_apex.name
		dn2.insert()
		dn2.submit()
		ewb2_res = make_solar_eway_bill_from_delivery_note(dn2.name)
		ewb2 = frappe.get_doc("Solar E-Way Bill", ewb2_res["solar_eway_bill"])
		ewb2.place_of_supply = "24-Gujarat"
		ewb2.vehicle_no = "GJ01DX2500"
		ewb2.distance_km = 52
		ewb2.save()
		validate_ewaybill_record(ewb2.name)
		generate_ewaybill_record(ewb2.name, allow_demo_mode=1)
		update_ewaybill_lifecycle(ewb2.name, "delivered")

		si2 = make_sales_invoice(so2.name)
		si2.solar_project = p_apex.name
		si2.insert()
		si2.submit()
		pe2 = get_payment_entry("Sales Invoice", si2.name, bank_account=ctx.cash_account)
		pe2.reference_no = "DEMO-FULL-APEX"
		pe2.reference_date = nowdate()
		pe2.insert()
		pe2.submit()

		inst2 = frappe.get_doc(
			{
				"doctype": "Solar Installation",
				"project": p_apex.name,
				"team_leader": emp_1,
				"installation_date": add_days(nowdate(), -14),
				"planned_completion": add_days(nowdate(), -4),
			}
		).insert()
		for row in inst2.checklist:
			row.status = "Completed"
			row.verified_by_supervisor = 1
		inst2.save()

		qc2 = frappe.get_doc("Installation Inspection", make_quality_inspection(inst2.name)["inspection"])
		qc2.inspector = emp_1
		for f in (
			"electrical_safety_ok",
			"wiring_inspection_ok",
			"panel_alignment_ok",
			"mounting_inspection_ok",
			"inverter_config_ok",
			"earthing_verified_ok",
			"performance_testing_ok",
		):
			qc2.set(f, 1)
		qc2.inspection_result = "Passed"
		qc2.save()

		com2 = frappe.get_doc("Solar Commissioning", make_commissioning(inst2.name)["commissioning"])
		com2.commissioned_by = emp_1
		com2.grid_sync_status = "Synchronized"
		com2.meter_reading_kwh = 12.4
		com2.status = "Completed"
		com2.save()

		hnd2 = frappe.get_doc("Solar Handover", make_handover(inst2.name)["handover"])
		hnd2.customer_signoff = 1
		hnd2.warranty_months = 60
		hnd2.status = "Completed"
		hnd2.save()
		frappe.db.set_value("Solar Project", p_apex.name, "status", "Completed")

		# Open & Completed Service Requests
		issue1 = frappe.get_doc(
			{
				"doctype": "Issue",
				"subject": "DEMO - String Voltage Check Request",
				"customer": cust2.name,
				"solar_project": p_apex.name,
				"solar_installation": inst2.name,
				"complaint_category": "Performance problem",
				"assigned_technician": emp_2,
			}
		).insert()
		visit1 = frappe.get_doc(
			{
				"doctype": "Solar Service Visit",
				"issue": issue1.name,
				"technician": emp_2,
				"visit_date": nowdate(),
			}
		).insert()
		create_parts_stock_entry(visit1.name, "DEMO-CAB-DC4", 1, wh)
		visit1.reload()
		visit1.visit_status = "Completed"
		visit1.resolution_notes = "Replaced damaged DC string cable segment and verified generation (DEMO)."
		visit1.rating = 5
		visit1.save()

		_get_or_create(
			"Issue",
			{"subject": "DEMO - Monitoring App Onboarding Enquiry"},
			{
				"subject": "DEMO - Monitoring App Onboarding Enquiry",
				"customer": cust1.name,
				"solar_project": solar_p1.name,
				"complaint_category": "General enquiry",
				"assigned_technician": emp_1,
			},
		)

	if not getattr(frappe.flags, "in_test", False):
		frappe.db.commit()
	return {"status": "ok", "project": solar_p1.name, "message": _("Demo data seeded successfully.")}
