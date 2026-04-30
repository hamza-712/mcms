"""Seed fleet demo data based on Meezan Logistics Excel sheet patterns."""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal
import random


class Command(BaseCommand):
    help = 'Seed fleet demo data for presentation'

    def handle(self, *args, **options):
        from mcms.apps.fleet.models import (
            Vehicle, VehicleDocument, FuelLog, VehicleExpense,
            Fine, Driver, DriverDocument, DriverVehicleAssignment,
            LeaveEntitlement, LeaveRequest, WageRecord,
            Contract, CompanyDocument, AlertConfiguration, DailyCheck, DailyCheckItem, DEFAULT_CHECKLIST,
        )

        today = date.today()

        self.stdout.write('Seeding alert configurations...')
        alert_defaults = {
            'mot': (60, 14, 3),
            'vehicle_insurance': (30, 7, 3),
            'road_tax': (30, 7, 3),
            'operator_licence': (90, 30, 7),
            'company_registration': (90, 30, 7),
            'council_contract': (60, 14, 3),
            'company_contract': (60, 14, 3),
            'employee_contract': (60, 14, 3),
            'driver_licence': (60, 14, 3),
            'dbs_check': (60, 14, 3),
            'right_to_work': (60, 14, 3),
            'vehicle_doc': (30, 7, 3),
            'company_doc': (30, 7, 3),
        }
        for doc_type, (light, full, red) in alert_defaults.items():
            AlertConfiguration.objects.update_or_create(
                doc_type=doc_type,
                defaults={'light_amber_days': light, 'full_amber_days': full, 'red_days': red, 'dashboard_enabled': True}
            )

        # ─── Vehicles ────────────────────────────────────────────────────────
        self.stdout.write('Seeding vehicles...')
        v1, _ = Vehicle.objects.update_or_create(
            registration='AB13 XYZ',
            defaults=dict(name='Sprinter 1', make='Mercedes-Benz', model='Sprinter 314 CDI',
                          year=2013, colour='White', vin='DEMO0000000000001', status='active')
        )
        v2, _ = Vehicle.objects.update_or_create(
            registration='CD22 XYZ',
            defaults=dict(name='Sprinter 2', make='Mercedes-Benz', model='Sprinter 314 CDI',
                          year=2022, colour='White', vin='DEMO0000000000002', status='active')
        )
        v3, _ = Vehicle.objects.update_or_create(
            registration='EF15 XYZ',
            defaults=dict(name='Sprinter 3', make='Mercedes-Benz', model='Sprinter 316 CDI',
                          year=2015, colour='Silver', vin='DEMO0000000000003', status='maintenance',
                          notes='Undergoing annual service — back in 3 days')
        )
        vehicles = [v1, v2, v3]

        # ─── Vehicle Documents ─────────────────────────────────────────────
        self.stdout.write('Seeding vehicle documents...')
        VehicleDocument.objects.filter(vehicle__in=vehicles).delete()

        docs = [
            # v1 — MOT due in 45 days (light amber), insurance OK, road tax due in 5 days (red)
            (v1, 'mot', 'MOT Certificate', today - timedelta(days=320), today + timedelta(days=45), 'DVSA'),
            (v1, 'insurance', 'Fleet Insurance', today - timedelta(days=60), today + timedelta(days=120), 'Insurer A'),
            (v1, 'road_tax', 'Vehicle Excise Duty', today - timedelta(days=360), today + timedelta(days=5), 'DVLA'),
            (v1, 'service', 'Full Service Record', today - timedelta(days=90), None, 'Authorised Dealer'),
            # v2 — All OK
            (v2, 'mot', 'MOT Certificate', today - timedelta(days=30), today + timedelta(days=335), 'DVSA'),
            (v2, 'insurance', 'Fleet Insurance', today - timedelta(days=60), today + timedelta(days=120), 'Insurer A'),
            (v2, 'road_tax', 'Vehicle Excise Duty', today - timedelta(days=10), today + timedelta(days=355), 'DVLA'),
            # v3 — MOT overdue (for demo impact)
            (v3, 'mot', 'MOT Certificate', today - timedelta(days=400), today - timedelta(days=35), 'DVSA'),
            (v3, 'insurance', 'Fleet Insurance', today - timedelta(days=60), today + timedelta(days=120), 'Insurer A'),
            (v3, 'road_tax', 'Vehicle Excise Duty', today - timedelta(days=180), today + timedelta(days=185), 'DVLA'),
        ]
        for vehicle, cat, title, issue, expiry, issued_by in docs:
            VehicleDocument.objects.create(
                vehicle=vehicle, category=cat, title=title,
                issue_date=issue, expiry_date=expiry, issued_by=issued_by
            )

        # ─── Company Documents ─────────────────────────────────────────────
        self.stdout.write('Seeding company documents...')
        CompanyDocument.objects.all().delete()
        company_docs = [
            ('operator_licence', "Standard National Operator's Licence", 'Traffic Commissioner',
             today - timedelta(days=730), today + timedelta(days=25), today + timedelta(days=55)),
            ('company_registration', 'Certificate of Incorporation — Demo Logistics Ltd',
             'Companies House', today - timedelta(days=1825), today + timedelta(days=180), None),
            ('council_contract', 'Council A — Delivery Contract',
             'Local Council A', today - timedelta(days=365), today + timedelta(days=90), today + timedelta(days=60)),
            ('council_contract', 'Council B — Collection Agreement',
             'Local Council B', today - timedelta(days=180), today + timedelta(days=185), today + timedelta(days=155)),
            ('insurance', 'Employers Liability Insurance',
             'Insurer B', today - timedelta(days=60), today + timedelta(days=120), None),
            ('insurance', 'Public Liability Insurance',
             'Insurer B', today - timedelta(days=60), today + timedelta(days=120), None),
        ]
        for cat, title, issuer, issue, expiry, renewal in company_docs:
            CompanyDocument.objects.create(
                category=cat, title=title, issuing_body=issuer,
                issue_date=issue, expiry_date=expiry, renewal_date=renewal
            )

        # ─── Drivers ──────────────────────────────────────────────────────
        self.stdout.write('Seeding drivers...')
        Driver.objects.all().delete()
        driver_data = [
            ('Person', 'Alpha', 'standard', Decimal('100'), date(2024, 8, 16),
             today + timedelta(days=730), today + timedelta(days=1095), today + timedelta(days=400)),
            ('Person', 'Beta', 'senior', Decimal('110'), date(2023, 3, 1),
             today + timedelta(days=45), today + timedelta(days=400), today + timedelta(days=800)),
            ('Person', 'Gamma', 'standard', Decimal('100'), date(2024, 1, 15),
             today + timedelta(days=200), today + timedelta(days=600), today + timedelta(days=500)),
            ('Person', 'Delta', 'senior', Decimal('110'), date(2022, 6, 1),
             today - timedelta(days=10), today + timedelta(days=300), today + timedelta(days=700)),
            ('Person', 'Epsilon', 'training', Decimal('80'), date(2025, 3, 10),
             today + timedelta(days=180), today + timedelta(days=730), today + timedelta(days=365)),
        ]
        drivers = []
        phones = ['07700 900001', '07700 900002', '07700 900003', '07700 900004', '07700 900005']
        for i, (fn, ln, rate, daily, joined, lic_exp, dbs_exp, rtw_exp) in enumerate(driver_data):
            d = Driver.objects.create(
                first_name=fn, last_name=ln,
                rate_type=rate, daily_rate=daily,
                join_date=joined,
                phone=phones[i],
                email=f'driver{i + 1}@example.co.uk',
                address=f'{10 + i} Demo Road', postcode='TE1 1ST',
                employment_type='permanent',
                status='active' if i < 4 else 'active',
                ni_number=f'ZZ{100000 + i}A',
                tax_code='1257L',
                licence_number=f'DEMO{700000 + i}AB9CD',
                licence_expiry=lic_exp,
                licence_categories='B, C1, CE',
                dbs_check_date=joined,
                dbs_expiry=dbs_exp,
                right_to_work_expiry=rtw_exp,
                emergency_contact_name='Emergency Contact',
                emergency_contact_phone='07700 900999',
            )
            drivers.append(d)

        # Driver Delta's licence is expired (for demo alert)
        asif = drivers[3]

        # ─── Driver Vehicle Assignments ────────────────────────────────────
        self.stdout.write('Seeding vehicle assignments...')
        DriverVehicleAssignment.objects.all().delete()
        DriverVehicleAssignment.objects.create(driver=drivers[0], vehicle=v1, assigned_date=date(2024, 8, 16), is_current=True)
        DriverVehicleAssignment.objects.create(driver=drivers[1], vehicle=v2, assigned_date=date(2024, 1, 1), is_current=True)
        DriverVehicleAssignment.objects.create(driver=drivers[2], vehicle=v3, assigned_date=date(2024, 1, 15), is_current=True)
        DriverVehicleAssignment.objects.create(driver=drivers[3], vehicle=v1, assigned_date=date(2023, 1, 1),
                                                end_date=date(2024, 8, 15), is_current=False)

        # ─── Fines ────────────────────────────────────────────────────────
        self.stdout.write('Seeding fines...')
        Fine.objects.all().delete()
        fines_data = [
            (v1, drivers[0], 'pcn', 'DEMO-PCN-0001', date(2025, 1, 14), today + timedelta(days=8), Decimal('65.00'), 'unpaid', True, 'one_run'),
            (v2, drivers[1], 'ulez', 'DEMO-ULEZ-0002', date(2025, 2, 3), today - timedelta(days=5), Decimal('180.00'), 'paid', False, 'one_run'),
            (v1, drivers[0], 'caz', 'DEMO-CAZ-0003', date(2025, 2, 18), today + timedelta(days=2), Decimal('100.00'), 'unpaid', True, 'spread', 4),
            (v3, drivers[2], 'cc', 'DEMO-CC-0004', date(2025, 3, 5), today - timedelta(days=20), Decimal('15.00'), 'paid', False, 'one_run'),
            (v2, None, 'pcn', 'DEMO-PCN-0005', date(2025, 3, 22), today + timedelta(days=18), Decimal('70.00'), 'appealing', False, 'one_run'),
            (v1, drivers[0], 'ulez', 'DEMO-ULEZ-0006', date(2025, 4, 1), today + timedelta(days=28), Decimal('180.00'), 'unpaid', True, 'one_run'),
        ]
        for row in fines_data:
            if len(row) == 10:
                veh, drv, ftype, ref, inc_date, due, amount, status, charge, ded_type = row
                spread = None
            else:
                veh, drv, ftype, ref, inc_date, due, amount, status, charge, ded_type, spread = row
            Fine.objects.create(
                vehicle=veh, driver=drv, fine_type=ftype, reference_number=ref,
                incident_date=inc_date, due_date=due, amount=amount, status=status,
                paid_amount=amount if status == 'paid' else None,
                paid_date=inc_date + timedelta(days=14) if status == 'paid' else None,
                paid_by='Company' if status == 'paid' else '',
                charge_to_driver=charge, deduction_type=ded_type,
                spread_weeks=spread,
                notes='Auto-generated demo entry',
            )

        # ─── Fuel Logs ────────────────────────────────────────────────────
        self.stdout.write('Seeding fuel logs...')
        FuelLog.objects.all().delete()
        fuel_entries = [
            (v1, drivers[0], today - timedelta(days=28), Decimal('60.5'), Decimal('98.10'), Decimal('16.35'), 45200),
            (v1, drivers[0], today - timedelta(days=21), Decimal('55.0'), Decimal('89.10'), Decimal('14.85'), 46800),
            (v1, drivers[0], today - timedelta(days=14), Decimal('62.0'), Decimal('100.44'), Decimal('16.74'), 48300),
            (v1, drivers[0], today - timedelta(days=7), Decimal('58.5'), Decimal('94.77'), Decimal('15.80'), 49700),
            (v2, drivers[1], today - timedelta(days=25), Decimal('70.0'), Decimal('113.40'), Decimal('18.90'), 22100),
            (v2, drivers[1], today - timedelta(days=18), Decimal('65.0'), Decimal('105.30'), Decimal('17.55'), 23800),
            (v2, drivers[1], today - timedelta(days=11), Decimal('68.0'), Decimal('110.16'), Decimal('18.36'), 25400),
            (v2, drivers[1], today - timedelta(days=4), Decimal('72.0'), Decimal('116.64'), Decimal('19.44'), 27100),
            (v3, drivers[2], today - timedelta(days=30), Decimal('63.0'), Decimal('102.06'), Decimal('17.01'), 61200),
            (v3, drivers[2], today - timedelta(days=15), Decimal('59.5'), Decimal('96.39'), Decimal('16.07'), 62900),
        ]
        for veh, drv, dt, litres, amount, vat, mileage in fuel_entries:
            FuelLog.objects.create(
                vehicle=veh, driver=drv, date=dt, litres=litres,
                amount=amount, vat_amount=vat, mileage_at_fill=mileage
            )

        # ─── Vehicle Expenses ──────────────────────────────────────────────
        self.stdout.write('Seeding vehicle expenses...')
        VehicleExpense.objects.all().delete()
        expenses = [
            (v1, 'tyre', today - timedelta(days=45), Decimal('320.00'), 'ATS Euromaster Bradford', 'Set of 4 tyres — Michelin Agilis'),
            (v1, 'repair', today - timedelta(days=10), Decimal('185.50'), 'Local Garage', 'Brake pads and discs — front axle'),
            (v2, 'service', today - timedelta(days=60), Decimal('450.00'), 'Mercedes-Benz Bradford', 'Scheduled 30k service'),
            (v3, 'service', today - timedelta(days=3), Decimal('520.00'), 'Mercedes-Benz Bradford', 'Annual service + oil change'),
            (v3, 'repair', today - timedelta(days=3), Decimal('280.00'), 'Mercedes-Benz Bradford', 'Replace auxiliary belt'),
            (v2, 'cleaning', today - timedelta(days=7), Decimal('35.00'), 'Bradford Valeting', 'Interior and exterior valet'),
        ]
        for veh, cat, dt, amount, supplier, desc in expenses:
            VehicleExpense.objects.create(
                vehicle=veh, category=cat, date=dt,
                amount=amount, supplier=supplier, description=desc
            )

        # ─── Daily Checks ─────────────────────────────────────────────────
        self.stdout.write('Seeding daily checks...')
        DailyCheck.objects.all().delete()
        checks_data = [
            (v1, drivers[0], today - timedelta(days=1), 49850, 'Full', 'pass'),
            (v2, drivers[1], today - timedelta(days=1), 27250, '3/4', 'pass'),
            (v3, drivers[2], today - timedelta(days=2), 63100, '1/2', 'fail'),
            (v1, drivers[0], today - timedelta(days=8), 49400, 'Full', 'pass'),
            (v2, drivers[1], today - timedelta(days=8), 26600, 'Full', 'pass'),
        ]
        for veh, drv, chk_date, odo, fuel, result in checks_data:
            chk = DailyCheck.objects.create(
                vehicle=veh, driver=drv, check_date=chk_date,
                odometer=odo, fuel_level=fuel, overall_result=result
            )
            for i, item_name in enumerate(DEFAULT_CHECKLIST):
                # Make v3 last check fail on tyres and bodywork
                if result == 'fail' and item_name in ['Tyres (pressure, condition, spare)', 'Bodywork (new damage)']:
                    status = 'fail'
                    notes = 'Requires attention before next run' if 'Tyre' in item_name else 'Scuff marks on rear nearside panel'
                else:
                    status = 'pass'
                    notes = ''
                DailyCheckItem.objects.create(
                    daily_check=chk, item_name=item_name, status=status, notes=notes
                )

        # ─── Leave Entitlements ────────────────────────────────────────────
        self.stdout.write('Seeding leave entitlements...')
        LeaveEntitlement.objects.all().delete()
        for drv in drivers:
            LeaveEntitlement.objects.create(
                driver=drv, year=2025, annual_days=Decimal('28'),
                carried_over=Decimal('2'), days_taken=Decimal(random.choice([3, 5, 7, 10]))
            )

        # ─── Leave Requests ───────────────────────────────────────────────
        self.stdout.write('Seeding leave requests...')
        LeaveRequest.objects.all().delete()
        leave_data = [
            (drivers[0], 'annual', date(2025, 3, 17), date(2025, 3, 21), Decimal('5'), True, 'approved'),
            (drivers[1], 'sick', date(2025, 2, 10), date(2025, 2, 12), Decimal('3'), True, 'approved'),
            (drivers[2], 'annual', today + timedelta(days=14), today + timedelta(days=18), Decimal('5'), True, 'pending'),
            (drivers[3], 'annual', date(2025, 1, 6), date(2025, 1, 10), Decimal('5'), True, 'approved'),
            (drivers[4], 'unpaid', today + timedelta(days=7), today + timedelta(days=7), Decimal('1'), False, 'pending'),
        ]
        for drv, ltype, start, end, days, paid, status in leave_data:
            LeaveRequest.objects.create(
                driver=drv, leave_type=ltype, start_date=start,
                end_date=end, days=days, is_paid=paid, status=status
            )

        # ─── Wage Records ─────────────────────────────────────────────────
        self.stdout.write('Seeding wage records...')
        WageRecord.objects.all().delete()
        wage_periods = [
            (date(2025, 3, 3), date(2025, 3, 9)),
            (date(2025, 3, 10), date(2025, 3, 16)),
            (date(2025, 3, 17), date(2025, 3, 23)),
            (date(2025, 3, 24), date(2025, 3, 30)),
        ]
        for drv in drivers[:4]:
            for i, (pstart, pend) in enumerate(wage_periods):
                days_d = Decimal(random.choice([4, 5, 6]))
                days_s = Decimal(random.choice([0, 1, 2]))
                bonus = Decimal('50') if i == 3 else Decimal('0')
                fine_ded = Decimal('65') if (drv == drivers[0] and i == 3) else Decimal('0')
                WageRecord.objects.create(
                    driver=drv, period_start=pstart, period_end=pend,
                    days_as_driver=days_d, days_as_sideman=days_s,
                    rate_type=drv.rate_type, daily_rate=drv.daily_rate,
                    bonus=bonus, fine_deductions=fine_ded,
                    advance_deductions=Decimal('0'), other_deductions=Decimal('0'),
                    status='finalised' if i < 3 else 'draft',
                )

        # ─── Contracts ────────────────────────────────────────────────────
        self.stdout.write('Seeding contracts...')
        Contract.objects.all().delete()
        contracts = [
            ('company', 'DPD UK — Collection & Delivery Agreement', 'DPD UK Ltd',
             date(2024, 4, 1), today + timedelta(days=180), Decimal('0'), 'active'),
            ('company', 'Amazon Logistics — Last Mile Delivery', 'Amazon UK Services Ltd',
             date(2024, 1, 1), today + timedelta(days=275), Decimal('0'), 'active'),
            ('company', 'Bradford Council — Waste Collection Support', 'Bradford MDC',
             date(2023, 6, 1), today + timedelta(days=60), Decimal('24000'), 'active'),
        ]
        for ctype, title, counterparty, start, end, val, status in contracts:
            Contract.objects.create(
                contract_type=ctype, title=title, counterparty=counterparty,
                start_date=start, end_date=end, contract_value=val, status=status,
                renewal_notice_days=30,
            )
        # Employee contracts for each driver
        for drv in drivers:
            Contract.objects.create(
                contract_type='employee',
                title=f'Employment Contract — {drv.full_name}',
                counterparty=drv.full_name,
                driver=drv,
                start_date=drv.join_date,
                end_date=None,
                status='active',
                renewal_notice_days=60,
            )

        self.stdout.write(self.style.SUCCESS(
            f'\n✅  Demo data seeded successfully!\n'
            f'   Vehicles: 3\n'
            f'   Drivers: {len(drivers)}\n'
            f'   Fines: {Fine.objects.count()}\n'
            f'   Fuel logs: {FuelLog.objects.count()}\n'
            f'   Expenses: {VehicleExpense.objects.count()}\n'
            f'   Daily checks: {DailyCheck.objects.count()}\n'
            f'   Wage records: {WageRecord.objects.count()}\n'
            f'   Contracts: {Contract.objects.count()}\n'
            f'   Company docs: {CompanyDocument.objects.count()}\n'
            f'\n   ⚠️  Alerts to demonstrate:\n'
            f'   🟡 Sprinter 1 MOT — due in 45 days\n'
            f'   🔴 Sprinter 1 Road Tax — due in 5 days\n'
            f'   ❗ Sprinter 3 MOT — OVERDUE (35 days ago)\n'
            f'   🔴 Driver Delta driving licence — EXPIRED\n'
            f'   🟡 Operator Licence — due in 25 days\n'
            f'   ❗ Sprinter 3 check — FAILED (tyres + bodywork)\n'
        ))
