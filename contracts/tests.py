from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Contract


class ContractModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("tester", password="pass12345")
        self.today = timezone.localdate()

    def make(self, **kwargs):
        data = {
            "owner": self.user,
            "counterparty": "شركة اختبار",
            "contract_type": Contract.ContractType.SERVICE,
            "start_date": self.today - timedelta(days=100),
            "end_date": self.today + timedelta(days=100),
        }
        data.update(kwargs)
        return Contract.objects.create(**data)

    def test_status_active(self):
        contract = self.make(end_date=self.today + timedelta(days=60))
        self.assertEqual(contract.status, "active")
        self.assertFalse(contract.is_expiring_soon)
        self.assertFalse(contract.is_critical)

    def test_status_expiring(self):
        contract = self.make(end_date=self.today + timedelta(days=20))
        self.assertEqual(contract.status, "expiring")
        self.assertTrue(contract.is_expiring_soon)
        self.assertFalse(contract.is_critical)

    def test_status_critical(self):
        contract = self.make(end_date=self.today + timedelta(days=5))
        self.assertTrue(contract.is_critical)

    def test_status_expired(self):
        contract = self.make(end_date=self.today - timedelta(days=3))
        self.assertEqual(contract.status, "expired")
        self.assertEqual(contract.days_left, -3)
        self.assertIn("منتهي منذ", contract.days_left_label)


class ContractViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("owner", password="pass12345")
        self.other = User.objects.create_user("other", password="pass12345")
        today = timezone.localdate()
        self.mine = Contract.objects.create(
            owner=self.user,
            counterparty="شركة النيل",
            contract_type=Contract.ContractType.MAINTENANCE,
            start_date=today - timedelta(days=30),
            end_date=today + timedelta(days=4),
        )
        self.not_mine = Contract.objects.create(
            owner=self.other,
            counterparty="شركة تانية",
            contract_type=Contract.ContractType.SUPPLY,
            start_date=today - timedelta(days=30),
            end_date=today + timedelta(days=40),
        )

    def test_login_required(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_dashboard_counts_and_isolation(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_count"], 1)
        self.assertEqual(response.context["expiring_count"], 1)
        self.assertEqual(len(response.context["critical_contracts"]), 1)
        self.assertNotContains(response, "شركة تانية")

    def test_search_filter(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("home"), {"q": "النيل"})
        self.assertEqual(len(response.context["contracts"]), 1)
        response = self.client.get(reverse("home"), {"q": "مفيش"})
        self.assertEqual(len(response.context["contracts"]), 0)

    def test_status_filter(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("home"), {"status": "expired"})
        self.assertEqual(len(response.context["contracts"]), 0)
        response = self.client.get(reverse("home"), {"status": "expiring"})
        self.assertEqual(len(response.context["contracts"]), 1)

    def test_excel_export(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("export-excel"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertTrue(response.content.startswith(b"PK"))

    def test_cannot_see_other_users_contract(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("contract-detail", args=[self.not_mine.pk]))
        self.assertEqual(response.status_code, 404)

    def test_create_contract_sets_owner(self):
        self.client.login(username="owner", password="pass12345")
        today = timezone.localdate()
        response = self.client.post(
            reverse("contract-create"),
            {
                "counterparty": "عقد جديد",
                "contract_type": "service",
                "start_date": today.isoformat(),
                "end_date": (today + timedelta(days=90)).isoformat(),
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Contract.objects.filter(counterparty="عقد جديد", owner=self.user).exists())
