"""
Management command: import_excel_jobs

Reads an Excel workbook (Van Report sheet) and creates:
  - Clients and ClientContracts
  - Jobs (one per data row)
  - Drivers (stub records for names found in the sheet)

Usage (inside Docker):
  python mcms/manage.py import_excel_jobs /app/data/accounts.xlsx
"""

import os
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


# Map company name in sheet → Client code we'll create
# Update these to match the company names in your Excel file
CLIENT_MAP = {
    'Client A': ('CLIENT-A', 'Client A Deliveries'),
    'Client B': ('CLIENT-B', 'Client B Internal'),
}

# Van registration → vehicle name fragment (best-guess for matching)
# Add your vehicle registrations here
VAN_REG_MAP = {
    'AB13XYZ': 'AB13XYZ',
    'CD22XYZ': 'CD22XYZ',
    'EF15XYZ': 'EF15XYZ',
}


class Command(BaseCommand):
    help = 'Import jobs from an Excel Van Report sheet'

    def add_arguments(self, parser):
        parser.add_argument('xlsx_path', type=str, help='Absolute path to the Excel file')

    def handle(self, *args, **options):
        path = options['xlsx_path']
        if not os.path.exists(path):
            raise CommandError(f'File not found: {path}')

        try:
            import openpyxl
        except ImportError:
            raise CommandError('openpyxl not installed. Run: pip install openpyxl')

        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        if 'Van Report ' not in wb.sheetnames:
            raise CommandError(f"Sheet 'Van Report ' not found. Sheets: {wb.sheetnames}")

        ws = wb['Van Report ']
        rows = list(ws.iter_rows(values_only=True))

        # Find header row
        header_row = None
        data_start = 0
        for i, row in enumerate(rows):
            if row[0] == 'S.NO':
                header_row = row
                data_start = i + 1
                break
        if not header_row:
            raise CommandError("Could not find header row (S.NO) in Van Report sheet")

        self.stdout.write(f'Header: {header_row}')
        self.stdout.write(f'Data starts at row {data_start + 1}')

        with transaction.atomic():
            self._run_import(rows[data_start:])

    def _run_import(self, data_rows):
        from mcms.apps.operations.models import Client, ClientContract, Job
        from mcms.apps.fleet.models import Vehicle, Driver

        # ── Step 1: Create clients ─────────────────────────────────────────
        clients = {}
        for sheet_name, (code, full_name) in CLIENT_MAP.items():
            c, created = Client.objects.get_or_create(
                code=code,
                defaults={
                    'name': full_name,
                    'is_active': True,
                    'notes': f'Auto-imported from Excel. Sheet company: {sheet_name}',
                }
            )
            clients[sheet_name] = c
            self.stdout.write(
                f'{"Created" if created else "Found"} client: {c.name} ({c.code})'
            )

        # ── Step 2: Create contracts ───────────────────────────────────────
        contracts = {}
        for sheet_name, client in clients.items():
            if sheet_name == 'Client A':
                contract, created = ClientContract.objects.get_or_create(
                    client=client,
                    label='Client A Standard Rate',
                    defaults={
                        'start_date': date(2024, 8, 16),
                        'is_active': True,
                        'service_rate': Decimal('220.00'),
                        'service_vat_rate': Decimal('20.00'),
                        'van_hire_rate': Decimal('90.00'),
                        'van_hire_vat_rate': Decimal('20.00'),
                        'driver_day_rate': Decimal('80.00'),
                        'sideman_day_rate': Decimal('50.00'),
                    }
                )
            else:
                contract, created = ClientContract.objects.get_or_create(
                    client=client,
                    label='Client B Standard Rate',
                    defaults={
                        'start_date': date(2024, 8, 16),
                        'is_active': True,
                        'service_rate': Decimal('100.00'),
                        'service_vat_rate': Decimal('0.00'),
                        'van_hire_rate': Decimal('0.00'),
                        'van_hire_vat_rate': Decimal('0.00'),
                        'driver_day_rate': Decimal('80.00'),
                        'sideman_day_rate': Decimal('50.00'),
                    }
                )
            contracts[sheet_name] = contract
            self.stdout.write(
                f'{"Created" if created else "Found"} contract: {contract.label}'
            )

        # ── Step 3: Build vehicle lookup (reg → Vehicle) ──────────────────
        vehicle_cache = {}
        for v in Vehicle.objects.all():
            reg = v.registration.upper().replace(' ', '')
            vehicle_cache[reg] = v
        self.stdout.write(f'Vehicles in DB: {list(vehicle_cache.keys())}')

        # ── Step 4: Build/create driver lookup ────────────────────────────
        driver_cache = {}
        for d in Driver.objects.all():
            driver_cache[d.full_name.lower()] = d

        def get_or_create_driver(name_str):
            """Find existing driver or create a stub."""
            if not name_str or name_str in ('-', 'No Side Man', 'Others / Van Booked'):
                return None
            key = name_str.strip().lower()
            if key in driver_cache:
                return driver_cache[key]
            parts = name_str.strip().split()
            first = parts[0] if parts else name_str
            last  = ' '.join(parts[1:]) if len(parts) > 1 else ''
            d, created = Driver.objects.get_or_create(
                first_name=first,
                last_name=last,
                defaults={
                    'join_date': date(2024, 8, 16),
                    'employment_type': 'contractor',
                    'status': 'active',
                    'daily_rate': Decimal('80.00'),
                    'address': 'Auto-created from Excel import',
                }
            )
            driver_cache[key] = d
            if created:
                self.stdout.write(f'  Created driver: {d.full_name}')
            return d

        # ── Step 5: Import jobs ───────────────────────────────────────────
        # Expected columns (0-indexed):
        # 0:S.NO 1:DATE 2:VAN# 3:Company 4:DRIVER 5:SIDEMAN
        # 6:InvoiceAmt 7:InvoiceVAT 8:VanPayment 9:VanPayVAT 10:TotalVanPayment
        # 11:Paid 12:Balance

        created_count = 0
        skipped_count = 0

        for row in data_rows:
            # Skip empty / totals rows
            if not row[0] or not isinstance(row[0], int):
                continue
            if not row[1] or not hasattr(row[1], 'date'):
                continue

            job_date    = row[1].date() if hasattr(row[1], 'date') else None
            van_str     = str(row[2] or '').strip()
            company_str = str(row[3] or '').strip()
            driver_str  = str(row[4] or '').strip()
            sideman_str = str(row[5] or '').strip()
            invoice_amt = Decimal(str(row[6] or 0))
            invoice_vat = Decimal(str(row[7] or 0))
            van_hire    = Decimal(str(row[8] or 0))
            van_hire_vat= Decimal(str(row[9] or 0))

            if not job_date or not van_str:
                skipped_count += 1
                continue

            # Resolve client (fall back to first client)
            default_client = next(iter(clients.values()))
            default_contract = next(iter(contracts.values()))
            client   = clients.get(company_str, default_client)
            contract = contracts.get(company_str, default_contract)

            # Resolve vehicle by reg prefix
            vehicle = None
            for reg_key, v in vehicle_cache.items():
                if van_str.upper().startswith(reg_key):
                    vehicle = v
                    break
            if not vehicle:
                reg = van_str.split(' ')[0].upper() if van_str else 'UNKNOWN'
                parts = van_str.split(' - ')
                v_name = parts[1] if len(parts) > 1 else reg
                vehicle, v_created = Vehicle.objects.get_or_create(
                    registration=reg,
                    defaults={
                        'name': v_name,
                        'make': parts[1].split()[0] if len(parts) > 1 else 'Unknown',
                        'model': parts[1].split()[1] if len(parts) > 1 and len(parts[1].split()) > 1 else 'Unknown',
                        'status': 'active',
                    }
                )
                vehicle_cache[reg] = vehicle
                if v_created:
                    self.stdout.write(f'  Created vehicle: {vehicle}')

            # Resolve driver
            driver  = get_or_create_driver(driver_str)
            sideman = get_or_create_driver(sideman_str)

            # Determine vehicle owner: client's van when hire cost is charged back
            if company_str == 'Client A' and van_hire > 0:
                vehicle_owner = Job.VehicleOwner.CLIENT
            else:
                vehicle_owner = Job.VehicleOwner.MEEZAN

            # Skip duplicates (same date + vehicle + driver)
            if Job.objects.filter(date=job_date, vehicle=vehicle, driver=driver).exists():
                skipped_count += 1
                continue

            Job.objects.create(
                date=job_date,
                job_type=Job.JobType.SERVICE,
                status=Job.Status.COMPLETED,
                client=client,
                contract=contract,
                vehicle=vehicle,
                vehicle_owner=vehicle_owner,
                driver=driver,
                driver_paid_by=Job.PaidBy.MEEZAN,
                sideman=sideman,
                sideman_paid_by=Job.PaidBy.MEEZAN if sideman else '',
                invoice_amount=invoice_amt,
                invoice_vat=invoice_vat,
                van_hire_cost=van_hire,
                van_hire_cost_vat=van_hire_vat,
                notes='Imported from Excel',
            )
            created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nDone. Created {created_count} jobs, skipped {skipped_count} rows.'
        ))
