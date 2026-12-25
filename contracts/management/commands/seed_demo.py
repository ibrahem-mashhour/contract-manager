"""Create the demo account and five sample contracts."""
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from contracts.models import Contract

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "Demo@12345"


def _minimal_pdf(lines):
    """Build a small but valid one-page PDF without extra dependencies."""
    text_ops = ["BT", "/F1 16 Tf", "60 780 Td", "18 TL"]
    for index, line in enumerate(lines):
        safe = line.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
        text_ops.append(f"({safe}) Tj T*")
    text_ops.append("ET")
    stream = "\n".join(text_ops).encode("latin-1", "replace")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode()
    )
    return bytes(out)


class Command(BaseCommand):
    help = "Seed the demo account and five sample contracts (idempotent)."

    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={"email": "demo@example.com", "first_name": "حساب"},
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
            self.stdout.write(self.style.SUCCESS(f"Created demo user: {DEMO_USERNAME} / {DEMO_PASSWORD}"))
        else:
            self.stdout.write("Demo user already exists.")

        if Contract.objects.filter(owner=user).exists():
            self.stdout.write("Demo contracts already exist, nothing to do.")
            return

        today = timezone.localdate()
        samples = [
            {
                "counterparty": "شركة النيل للتقنية",
                "contract_type": Contract.ContractType.MAINTENANCE,
                "start_date": today - timedelta(days=360),
                "end_date": today + timedelta(days=4),
                "auto_renew": True,
                "notes": "صيانة دورية لخوادم الشركة، زيارتان شهريًا.",
            },
            {
                "counterparty": "مؤسسة الأمل التجارية",
                "contract_type": Contract.ContractType.SUPPLY,
                "start_date": today - timedelta(days=200),
                "end_date": today + timedelta(days=22),
                "auto_renew": False,
                "notes": "توريد أجهزة حاسب ومستلزمات شبكات.",
            },
            {
                "counterparty": "برج المعادي للأعمال",
                "contract_type": Contract.ContractType.LEASE,
                "start_date": today - timedelta(days=120),
                "end_date": today + timedelta(days=245),
                "auto_renew": True,
                "notes": "إيجار المكتب رقم 12 بالدور الثالث، شامل الخدمات.",
            },
            {
                "counterparty": "شركة دلتا للحلول البرمجية",
                "contract_type": Contract.ContractType.SERVICE,
                "start_date": today - timedelta(days=400),
                "end_date": today - timedelta(days=15),
                "auto_renew": False,
                "notes": "تطوير وصيانة الموقع القديم. لم يتم التجديد.",
            },
            {
                "counterparty": "مكتب المحاسبة المتحد",
                "contract_type": Contract.ContractType.OTHER,
                "start_date": today - timedelta(days=300),
                "end_date": today + timedelta(days=6),
                "auto_renew": False,
                "notes": "إعداد الإقرارات الضريبية السنوية.",
            },
        ]

        for index, data in enumerate(samples):
            contract = Contract(owner=user, **data)
            if index in (0, 2):
                contract.pdf_file.save(
                    f"sample-contract-{index + 1}.pdf",
                    ContentFile(
                        _minimal_pdf(
                            [
                                "Sample contract",
                                (data["counterparty"].encode("ascii", "ignore").decode().strip() or "Sample counterparty"),
                                f"Start: {data['start_date']}",
                                f"End: {data['end_date']}",
                                "This is a demo file generated by seed_demo.",
                            ]
                        ),
                        name=f"sample-contract-{index + 1}.pdf",
                    ),
                    save=True,
                )
            contract.save()
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(samples)} demo contracts."))
