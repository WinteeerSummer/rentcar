"""Тесты ЛР1: главная, о компании, контакты, политика, справочник HTML, демо-данные."""
import re
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from car_rental.models import BodyType, Car, CarModel, CarPark
from faq.models import FAQ
from news.models import Article
from pages.models import CompanyHistory, CompanyInfo, Employee
from partners.models import Partner
from promos.models import PromoCode
from reviews.models import Review
from vacancies.models import Vacancy


@pytest.fixture
def car(db):
    body = BodyType.objects.create(name='Кроссовер')
    model = CarModel.objects.create(brand='Kia', model_name='Sportage', body_type=body)
    park = CarPark.objects.create(name='Центральный', address='г. Минск')
    return Car.objects.create(
        license_plate='7777 AA-7', car_model=model, car_park=park,
        year=2023, car_value=Decimal('50000'), daily_price=Decimal('120.00'),
    )


@pytest.fixture
def tmp_media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


# ─── Главная страница ─────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestHome:
    def test_has_logo_banner_catalog_partners_sections(self, client, car):
        content = client.get(reverse('pages:home')).content.decode()
        assert 'img/logo.svg' in content                       # логотип
        assert 'banner-1-1200.jpg' in content                  # баннер
        assert 'banner-3-600.jpg' in content                   # несколько картинок баннера
        assert 'Kia Sportage' in content                       # каталог
        assert 'В корзину' in content
        assert 'Наши партнёры' in content

    def test_context(self, client, car):
        response = client.get(reverse('pages:home'))
        assert list(response.context['cars']) == [car]
        assert response.context['body_types'][0].cars_count == 1

    def test_latest_article_shown(self, client):
        Article.objects.create(title='Старая', summary='s', content='c', is_published=True,
                               published_at=timezone.now() - timedelta(days=5))
        Article.objects.create(title='Свежая новость', summary='Кратко о свежей', content='c', is_published=True)
        content = client.get(reverse('pages:home')).content.decode()
        assert 'Свежая новость' in content and 'Кратко о свежей' in content
        assert 'Старая' not in content

    def test_sidebar_navigation_lists_body_types(self, client, car):
        response = client.get(reverse('pages:home'))
        assert [b.name for b in response.context['nav_body_types']] == ['Кроссовер']
        assert 'Каталог по кузову' in response.content.decode()

    def test_microdata_meta_and_icon_present(self, client):
        content = client.get(reverse('pages:home')).content.decode()
        for fragment in (
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
            '<link rel="icon"',
            '<link rel="preconnect" href="https://fonts.googleapis.com">',
            'itemtype="https://schema.org/AutoRental"',
            '<main id="main"',
            '<footer',
        ):
            assert fragment in content
        assert re.search(r'<title>.+</title>', content)
        assert len(re.findall(r'<main\b', content)) == 1       # на странице один main


# ─── О компании, контакты, политика ──────────────────────────────────────────

@pytest.mark.django_db
class TestAboutContactsPrivacy:
    def test_about_shows_all_blocks(self, client):
        company = CompanyInfo.objects.create(
            text='Текст о компании', requisites='УНП 123', certificate='СВИДЕТЕЛЬСТВО\nномер 8241',
        )
        CompanyHistory.objects.create(company_info=company, year=2016, description='Основание')
        content = client.get(reverse('pages:about')).content.decode()
        assert 'Текст о компании' in content
        assert '<video' in content and '<track' in content
        assert 'Основание' in content and '2016' in content
        assert 'УНП 123' in content
        assert 'СВИДЕТЕЛЬСТВО<br>номер 8241' in content

    def test_about_without_company(self, client):
        assert 'ещё не добавлена' in client.get(reverse('pages:about')).content.decode()

    def test_contacts_employee_microdata_and_tel(self, client):
        Employee.objects.create(last_name='Тест', first_name='Тестов', position='Тестировщик',
                                phone='+375 (29) 123-45-67', email='t@example.com')
        content = client.get(reverse('pages:contacts')).content.decode()
        assert 'itemtype="https://schema.org/Person"' in content
        assert 'href="tel:+375291234567"' in content
        assert 'mailto:t@example.com' in content
        assert '<iframe' in content

    def test_privacy_has_content(self, client):
        content = client.get(reverse('pages:privacy')).content.decode()
        assert 'Политика конфиденциальности' in content
        assert 'в разработке' not in content
        assert '<dl>' in content


# ─── Справочник HTML ─────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestHtmlGuide:
    def test_get_contains_main_demos(self, client):
        response = client.get(reverse('pages:html_guide'))
        assert response.status_code == 200
        content = response.content.decode()
        for fragment in (
            'itemscope', '<details', '<summary', '<fieldset', '<legend', '<datalist', 'multiple',
            '<textarea', 'colspan="3"', 'rowspan="2"', 'headers="t-eco', '<video', '<audio', '<iframe', '<object',
            '<embed',
            '<wbr>', '<blockquote cite=', '<q cite=', '<cite>', 'tabindex="-1"', 'contenteditable="true"',
            'spellcheck="false"', 'download', '<picture>', 'srcset=', 'type="file"', 'type="button"',
        ):
            assert fragment in content, fragment

    def test_ids_are_unique(self, client):
        content = client.get(reverse('pages:html_guide')).content.decode()
        ids = re.findall(r'\sid="([^"]+)"', content)
        duplicates = {i for i in ids if ids.count(i) > 1}
        assert not duplicates, duplicates

    def test_label_for_targets_exist(self, client):
        content = client.get(reverse('pages:html_guide')).content.decode()
        ids = set(re.findall(r'\sid="([^"]+)"', content))
        for target in re.findall(r'<label[^>]*\sfor="([^"]+)"', content):
            assert target in ids, target

    def test_headers_attribute_targets_exist(self, client):
        content = client.get(reverse('pages:html_guide')).content.decode()
        ids = set(re.findall(r'<\w+\b[^>]*?\sid="([^"]+)"', content))
        for value in re.findall(r'<t[dh]\b[^>]*?\sheaders="([^"]+)"', content):
            for target in value.split():
                assert target in ids, target

    def test_cookies_are_not_shown(self, client):
        client.cookies['marker'] = 'SECRETVALUE123'
        content = client.get(reverse('pages:html_guide')).content.decode()
        assert 'SECRETVALUE123' not in content
        assert '<th scope="row">Cookie</th>' not in content
        assert '<th scope="row">Authorization</th>' not in content

    def test_upload_requires_login(self, client, tmp_media):
        file = SimpleUploadedFile('doc.txt', b'hello')
        response = client.post(reverse('pages:html_guide'), {'document': file})
        assert response.status_code == 302
        assert '/users/login/' in response.url
        assert not (tmp_media / 'uploads').exists()

    def test_upload_success(self, auth_client, user, tmp_media):
        file = SimpleUploadedFile('мой файл.txt', b'hello')
        response = auth_client.post(reverse('pages:html_guide'), {'document': file}, follow=True)
        assert 'загружен на сервер' in response.content.decode()
        saved = list((tmp_media / 'uploads' / str(user.pk)).iterdir())
        assert len(saved) == 1 and saved[0].read_bytes() == b'hello'

    def test_upload_without_file(self, auth_client, tmp_media):
        response = auth_client.post(reverse('pages:html_guide'), {}, follow=True)
        assert 'Выберите файл' in response.content.decode()

    def test_upload_rejects_wrong_extension(self, auth_client, tmp_media):
        file = SimpleUploadedFile('virus.exe', b'MZ')
        response = auth_client.post(reverse('pages:html_guide'), {'document': file}, follow=True)
        assert 'Допустимые типы файлов' in response.content.decode()
        assert not (tmp_media / 'uploads').exists()

    def test_upload_rejects_big_file(self, auth_client, tmp_media):
        file = SimpleUploadedFile('big.txt', b'x' * (2 * 1024 * 1024 + 1))
        response = auth_client.post(reverse('pages:html_guide'), {'document': file}, follow=True)
        assert 'слишком большой' in response.content.decode()


# ─── Демо-данные ─────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestSeedCommand:
    def test_seed_fills_tables_and_is_idempotent(self, tmp_media):
        call_command('seed_lr1')
        counts = (
            Partner.objects.count(), CompanyInfo.objects.count(), Employee.objects.count(),
            Article.objects.filter(is_published=True).count(), FAQ.objects.count(),
            Vacancy.objects.count(), Review.objects.count(), PromoCode.objects.count(),
        )
        assert counts == (5, 1, 12, 7, 5, 4, 4, 5)
        call_command('seed_lr1')
        assert counts == (
            Partner.objects.count(), CompanyInfo.objects.count(), Employee.objects.count(),
            Article.objects.filter(is_published=True).count(), FAQ.objects.count(),
            Vacancy.objects.count(), Review.objects.count(), PromoCode.objects.count(),
        )

    def test_seed_attaches_images_and_certificate(self, tmp_media):
        call_command('seed_lr1')
        assert Partner.objects.first().logo
        assert Employee.objects.first().photo
        assert Article.objects.first().image
        company = CompanyInfo.objects.get()
        assert company.logo and 'Реестровый номер' in company.certificate
        assert company.history.count() == 5

    def test_seed_fills_certificate_of_existing_company(self, tmp_media):
        CompanyInfo.objects.create(text='Уже есть')
        call_command('seed_lr1')
        company = CompanyInfo.objects.get()
        assert company.text == 'Уже есть' and company.certificate

    def test_seeded_promos_split_active_and_archive(self, client, tmp_media):
        call_command('seed_lr1')
        response = client.get(reverse('promos:list'))
        assert len(response.context['active_promos']) == 3
        assert len(response.context['archived_promos']) == 2

    def test_seeded_pages_render(self, client, tmp_media):
        call_command('seed_lr1')
        for name in ('pages:home', 'pages:about', 'pages:contacts', 'news:list', 'faq:list',
                     'vacancies:list', 'reviews:list', 'promos:list'):
            assert client.get(reverse(name)).status_code == 200, name


# ─── Страницы с микроданными и семантикой ────────────────────────────────────

@pytest.mark.django_db
class TestSemanticPages:
    def test_faq_uses_details_with_first_open(self, client):
        FAQ.objects.create(question='Первый вопрос?', answer='Первый ответ')
        FAQ.objects.create(question='Второй вопрос?', answer='Второй ответ')
        content = client.get(reverse('faq:list')).content.decode()
        assert content.count('<details') >= 3          # два вопроса + календарь в подвале
        assert '<details open' in content
        assert 'Первый ответ' in content
        assert '<dl' in content and '<dfn' in content

    def test_news_list_has_read_more_button(self, client):
        Article.objects.create(title='Заголовок', summary='Кратко', content='Полный', is_published=True)
        content = client.get(reverse('news:list')).content.decode()
        assert 'Читать далее' in content
        assert 'itemtype="https://schema.org/NewsArticle"' in content

    def test_news_detail_microdata(self, client):
        article = Article.objects.create(title='Заголовок', summary='Кратко', content='Полный', is_published=True)
        content = client.get(reverse('news:detail', args=[article.pk])).content.decode()
        assert 'itemprop="articleBody"' in content and 'itemprop="dateModified"' in content

    def test_reviews_guest_button_leads_to_registration(self, client):
        content = client.get(reverse('reviews:list')).content.decode()
        assert reverse('users:register') in content and 'Добавить отзыв' in content

    def test_reviews_authenticated_button_leads_to_form(self, auth_client):
        content = auth_client.get(reverse('reviews:list')).content.decode()
        assert reverse('reviews:add') in content

    def test_review_microdata(self, client):
        Review.objects.create(name='Анна', rating=4, text='Хорошо', is_approved=True)
        content = client.get(reverse('reviews:list')).content.decode()
        assert 'schema.org/Review' in content and 'itemprop="ratingValue"' in content

    def test_vacancy_and_promo_microdata(self, client):
        Vacancy.objects.create(title='Менеджер', description='Описание')
        today = timezone.localdate()
        PromoCode.objects.create(code='X10', discount_pct=10, valid_from=today, valid_to=today + timedelta(days=3))
        assert 'schema.org/JobPosting' in client.get(reverse('vacancies:list')).content.decode()
        assert 'schema.org/Offer' in client.get(reverse('promos:list')).content.decode()


# ─── Регистрация с возвратом (next) ──────────────────────────────────────────

@pytest.mark.django_db
class TestRegisterNext:
    def data(self, **extra):
        data = {
            'username': 'newuser', 'first_name': 'Пётр', 'last_name': 'Петров', 'email': 'new@example.com',
            'password1': 'Str0ng!Pass_91', 'password2': 'Str0ng!Pass_91',
            'phone': '+375 (29) 123-45-67', 'birth_date': '1990-01-01', 'address': 'Минск',
        }
        data.update(extra)
        return data

    def test_get_keeps_next_in_form(self, client):
        response = client.get(reverse('users:register') + '?next=/reviews/add/')
        assert 'name="next" value="/reviews/add/"' in response.content.decode()

    def test_register_redirects_to_next(self, client):
        response = client.post(reverse('users:register'), self.data(next='/reviews/add/'))
        assert response.status_code == 302
        assert response.url == '/reviews/add/'

    def test_register_ignores_external_next(self, client):
        response = client.post(reverse('users:register'), self.data(next='https://evil.example.com/'))
        assert response.status_code == 302
        assert response.url == reverse('pages:home')
