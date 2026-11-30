import pytest
from django.urls import reverse

from partners.models import Partner


@pytest.mark.django_db
class TestPartnerModel:
    def test_str(self):
        assert str(Partner.objects.create(name='АвтоСтрах', website='https://example.com/')) == 'АвтоСтрах'

    def test_ordering_by_order_then_name(self):
        Partner.objects.create(name='Б', website='https://b.example.com/', order=2)
        Partner.objects.create(name='А', website='https://a.example.com/', order=2)
        Partner.objects.create(name='В', website='https://c.example.com/', order=1)
        assert list(Partner.objects.values_list('name', flat=True)) == ['В', 'А', 'Б']

    def test_name_unique(self):
        from django.db import IntegrityError
        Partner.objects.create(name='Дубль', website='https://example.com/')
        with pytest.raises(IntegrityError):
            Partner.objects.create(name='Дубль', website='https://example.org/')


@pytest.mark.django_db
class TestPartnersOnHome:
    def test_active_partner_shown_with_link(self, client):
        Partner.objects.create(name='ШинаПлюс', website='https://shinaplus.example.com/')
        response = client.get(reverse('pages:home'))
        content = response.content.decode()
        assert 'ШинаПлюс' in content
        assert 'href="https://shinaplus.example.com/"' in content

    def test_inactive_partner_hidden(self, client):
        Partner.objects.create(name='Скрытый', website='https://example.com/', is_active=False)
        response = client.get(reverse('pages:home'))
        assert 'Скрытый' not in response.content.decode()

    def test_admin_registered(self, superuser, client):
        client.force_login(superuser)
        response = client.get(reverse('admin:partners_partner_changelist'))
        assert response.status_code == 200
