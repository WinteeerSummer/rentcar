"""
Заполнение базы демонстрационными данными для ЛР1.

    python manage.py seed_lr1

Команда безопасна для повторного запуска: существующие записи не дублируются.
Картинки (логотипы партнёров, фото сотрудников, иллюстрации новостей) берутся
из папки static/seed/ — они созданы генератором изображений.
"""
import logging
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from car_rental.models import Car
from faq.models import FAQ
from news.models import Article
from pages.models import CompanyHistory, CompanyInfo, Employee
from partners.models import Partner
from promos.models import PromoCode
from reviews.models import Review
from vacancies.models import Vacancy

logger = logging.getLogger(__name__)

SEED_DIR = Path(settings.BASE_DIR) / 'static' / 'seed'

PARTNERS = [
    ('АвтоСтрах', 'https://avtostrakh.example.com/', 'Страхование автомобилей (КАСКО, ОСАГО)', 'partners/avtostrakh.png'),
    ('БелТопливо', 'https://beltoplivo.example.com/', 'Сеть автозаправочных станций', 'partners/beltoplivo.png'),
    ('ШинаПлюс', 'https://shinaplus.example.com/', 'Шины и сезонная замена колёс', 'partners/shinaplus.png'),
    ('Мойка24', 'https://moyka24.example.com/', 'Автомойки и химчистка салона', 'partners/moyka24.png'),
    ('Транзит-Сервис', 'https://transit.example.com/', 'Технический осмотр и эвакуация', 'partners/transit.png'),
]

COMPANY_TEXT = (
    'RentCar — компания по прокату автомобилей в Минске. Мы работаем с 2016 года и предлагаем седаны, '
    'кроссоверы, минивэны и универсалы на любой срок: от одних суток до нескольких месяцев.\n\n'
    'Все автомобили проходят техническое обслуживание перед выдачей, застрахованы и укомплектованы '
    'необходимыми принадлежностями. Оформить прокат можно онлайн: выберите автомобиль, добавьте его в корзину '
    'и оплатите заказ.'
)

COMPANY_HISTORY = [
    (2016, 'Основание компании и открытие первого пункта проката в Минске.'),
    (2018, 'Автопарк вырос до 30 автомобилей, открыт второй пункт выдачи.'),
    (2020, 'Запуск онлайн-бронирования на сайте.'),
    (2023, 'Партнёрские программы со страховыми компаниями и автосервисами.'),
    (2026, 'Корзина заказа, оплата онлайн и программа промокодов для постоянных клиентов.'),
]

COMPANY_REQUISITES = (
    'ООО «РентКар Групп»\n'
    'УНП: 123456789\n'
    'Юридический адрес: 220030, г. Минск, ул. Ленина, 47\n'
    'Расчётный счёт: BY00 0000 0000 0000 0000 0000 0000 (демонстрационные данные)\n'
    'Банк: ОАО «Демо-банк», БИК 000000000'
)

COMPANY_CERTIFICATE = (
    'СВИДЕТЕЛЬСТВО\n'
    'о внесении сведений в Единый реестр прокатных компаний\n'
    '\n'
    'г. Минск                                                    12 января 2019 г.\n'
    '\n'
    'Общество с ограниченной ответственностью «РентКар Групп»\n'
    '(УНП 123456789)\n'
    'Реестровый номер: 8241\n'
    '\n'
    'Директор ассоциации: Осауленко А.П.\n'
    'Ассоциация «Объединение прокатных компаний»\n'
    '220030, г. Минск, ул. Ленина, 47. Тел. +375 (17) 123-45-67, e-mail: office@example.com\n'
    '(демонстрационный документ учебного проекта)'
)

EMPLOYEES = [
    ('Петров', 'Алексей', 'Иванович', 'Директор', 'Руководит компанией, отвечает за стратегию и партнёров.',
     '+375 (29) 111-22-33', 'petrov@rentcar.example.com', date(1981, 4, 12), 'employees/petrov.jpg', 1),
    ('Сидорова', 'Мария', 'Андреевна', 'Менеджер по прокату', 'Консультирует клиентов, оформляет договоры и выдачу автомобилей.',
     '+375 (33) 222-33-44', 'sidorova@rentcar.example.com', date(1992, 9, 3), 'employees/sidorova.jpg', 2),
    ('Кузнецов', 'Дмитрий', 'Сергеевич', 'Технический специалист', 'Проверяет техническое состояние автомобилей перед выдачей.',
     '+375 (44) 333-44-55', 'kuznetsov@rentcar.example.com', date(1988, 1, 25), 'employees/kuznetsov.jpg', 3),
    ('Новикова', 'Елена', 'Викторовна', 'Бухгалтер', 'Ведёт расчёты с клиентами, выставляет счета и акты.',
     '+375 (25) 444-55-66', 'novikova@rentcar.example.com', date(1990, 6, 18), 'employees/novikova.jpg', 4),
    # ЛР3: в таблице сотрудников должно быть не менее 10 записей
    ('Волков', 'Игорь', 'Павлович', 'Водитель-перегонщик', 'Доставляет автомобили клиентам и возвращает их в автопарк.',
     '+375 (29) 555-66-77', 'volkov@rentcar.example.com', date(1985, 11, 2), 'employees/volkov.jpg', 5),
    ('Лебедева', 'Анна', 'Олеговна', 'Администратор пункта выдачи', 'Встречает клиентов, проверяет документы и выдаёт ключи.',
     '+375 (33) 666-77-88', 'lebedeva@rentcar.example.com', date(1995, 3, 21), 'employees/lebedeva.jpg', 6),
    ('Орлов', 'Максим', 'Игоревич', 'Автомеханик', 'Выполняет техническое обслуживание и мелкий ремонт автомобилей.',
     '+375 (44) 777-88-99', 'orlov@rentcar.example.com', date(1987, 7, 9), 'employees/orlov.jpg', 7),
    ('Зайцева', 'Ольга', 'Николаевна', 'Менеджер по продажам', 'Подбирает автомобили и сопровождает корпоративных клиентов.',
     '+375 (25) 888-99-00', 'zaitseva@rentcar.example.com', date(1993, 12, 30), 'employees/zaitseva.jpg', 8),
    ('Морозов', 'Павел', 'Андреевич', 'Детейлер', 'Готовит автомобили к выдаче: мойка, химчистка и полировка.',
     '+375 (29) 123-98-76', 'morozov@rentcar.example.com', date(1998, 5, 14), 'employees/morozov.jpg', 9),
    ('Фёдорова', 'Светлана', 'Ивановна', 'Юрист', 'Составляет договоры проката и сопровождает спорные ситуации.',
     '+375 (33) 234-87-65', 'fedorova@rentcar.example.com', date(1984, 8, 27), 'employees/fedorova.jpg', 10),
    ('Григорьев', 'Артём', 'Сергеевич', 'Диспетчер', 'Принимает заказы и распределяет автомобили по пунктам выдачи.',
     '+375 (44) 345-76-54', 'grigoriev@rentcar.example.com', date(2000, 2, 6), 'employees/grigoriev.jpg', 11),
    ('Белова', 'Дарья', 'Алексеевна', 'Маркетолог', 'Ведёт рекламу сайта, акции и промокоды.',
     '+375 (25) 456-65-43', 'belova@rentcar.example.com', date(1996, 10, 11), 'employees/belova.jpg', 12),
]

NEWS = [
    ('Новые поступления в автопарке', 'В автопарк RentCar поступили десять новых автомобилей 2025 модельного года.',
     'Мы обновили автопарк: добавили седаны, кроссоверы и два минивэна. Все автомобили оснащены климат-контролем, '
     'камерами заднего вида и системами помощи при парковке.\n\nНовинки уже доступны в каталоге — добавьте понравившийся '
     'автомобиль в корзину и оформите заказ онлайн.', 'news/news-1.jpg', 1),
    ('Зимняя резина без доплат', 'С ноября все автомобили RentCar выдаются на зимней резине без дополнительной платы.',
     'Мы заботимся о безопасности: с 1 ноября по 31 марта автомобили комплектуются зимними шинами '
     'в партнёрском шиномонтаже «ШинаПлюс».\n\nНа заказ доступны также цепи противоскольжения и детские кресла.', 'news/news-2.jpg', 5),
    ('Акция выходного дня', 'При аренде на выходные действует скидка 10% по промокоду WEEKEND10.',
     'Бронируйте автомобиль с пятницы по понедельник и получайте скидку 10%. Введите промокод WEEKEND10 в корзине, '
     'и стоимость проката пересчитается автоматически.\n\nАкция действует для всех классов автомобилей.', 'news/news-3.jpg', 12),
    ('Расширяем автопарк', 'Мы открываем второй пункт выдачи и увеличиваем автопарк до пятидесяти автомобилей.',
     'В следующем месяце откроется пункт выдачи рядом с аэропортом. Это позволит получать и возвращать автомобили '
     'в любое время суток.\n\nСледите за новостями на сайте.', 'news/news-4.jpg', 20),
    ('Детские кресла бесплатно', 'Для семей с детьми до семи лет детское кресло теперь выдаётся вместе с автомобилем бесплатно.',
     'Безопасность маленьких пассажиров — наш приоритет. Кресла разных групп проходят дезинфекцию после каждой аренды '
     'и проверяются механиком.\n\nУкажите возраст ребёнка при оформлении заказа, и мы подготовим подходящую модель. '
     'Установить кресло поможет сотрудник пункта выдачи.\n\nУслуга действует для всех классов автомобилей и не требует '
     'предварительной оплаты.', 'news/news-5.jpg', 27),
    ('Электромобили в прокате', 'В каталоге появились первые три электромобиля с запасом хода более четырёхсот километров.',
     'Мы запускаем пилотный проект: три электромобиля уже ждут клиентов. Зарядка в пунктах выдачи бесплатна '
     'в течение первых суток аренды.\n\nДля поездок по городу электромобиль экономичнее и тише, а для дальних маршрутов '
     'мы подскажем станции быстрой зарядки на карте.\n\nОтзывы о новинках просим оставлять на странице «Отзывы».',
     'news/news-6.jpg', 34),
    ('Круглосуточная поддержка', 'Служба поддержки RentCar теперь отвечает на обращения круглосуточно, без выходных.',
     'С этого месяца связаться с нами можно в любое время: по телефону, электронной почте и через форму на странице '
     '«Контакты».\n\nДежурный специалист поможет при поломке, подскажет ближайший сервис и при необходимости организует '
     'замену автомобиля.\n\nКачество обслуживания мы оцениваем по вашим отзывам — спасибо, что делитесь мнением.',
     'news/news-7.jpg', 41),
]

FAQS = [
    ('Какие документы нужны для проката?', 'Паспорт и действующее водительское удостоверение. Водительский стаж — от 2 лет, возраст — от 18 лет.', 3),
    ('Нужно ли вносить залог?', 'Да, размер залога зависит от класса автомобиля. Залог возвращается при сдаче автомобиля без повреждений.', 8),
    ('Можно ли вернуть автомобиль в другом городе?', 'Возврат в другом пункте выдачи возможен по предварительному согласованию с менеджером.', 15),
    ('Как применить промокод?', 'Введите промокод в корзине в поле «Промокод» и нажмите «Применить» — скидка отобразится в итоговой сумме.', 22),
    ('Что входит в стоимость проката?', 'Страхование ОСАГО, техническое обслуживание и базовая комплектация. Топливо оплачивается отдельно.', 30),
]

VACANCIES = [
    ('Менеджер по прокату автомобилей', 'Консультирование клиентов, оформление договоров, выдача и приём автомобилей.\n\nТребования: опыт в продажах от 1 года, грамотная речь, ответственность.', True),
    ('Технический специалист', 'Проверка технического состояния автомобилей, мелкий ремонт, подготовка к выдаче.\n\nТребования: профильное образование, опыт работы в автосервисе.', True),
    ('Мойщик автомобилей', 'Мойка и уборка салона автомобилей после проката. Сменный график.', True),
    ('Бухгалтер (архив)', 'Позиция закрыта.', False),
]

REVIEWS = [
    ('Андрей К.', 5, 'Брал автомобиль на выходные — всё быстро и без лишних вопросов. Машина чистая, заправлена. Рекомендую!'),
    ('Ольга М.', 4, 'Хороший выбор автомобилей и удобный сайт. Оформила заказ через корзину за пять минут. Хотелось бы больше пунктов выдачи.'),
    ('Игорь С.', 5, 'Пользуюсь RentCar не первый раз. Цены честные, скидки по промокодам действительно работают.'),
    ('Наталья В.', 3, 'В целом нормально, но пришлось немного подождать при выдаче автомобиля.'),
]


CAR_PHOTOS = {
    ('Toyota', 'Camry'): 'cars/toyota-camry.jpg',
    ('Toyota', 'RAV4'): 'cars/toyota-rav4.jpg',
    ('Volkswagen', 'Passat'): 'cars/vw-passat.jpg',
    ('Volkswagen', 'Tiguan'): 'cars/vw-tiguan.jpg',
    ('BMW', '320i'): 'cars/bmw-320i.jpg',
    ('BMW', 'X5'): 'cars/bmw-x5.jpg',
    ('Mercedes', 'E-Class'): 'cars/mercedes-e.jpg',
    ('Kia', 'Sportage'): 'cars/kia-sportage.jpg',
    ('Hyundai', 'Sonata'): 'cars/hyundai-sonata.jpg',
    ('Skoda', 'Octavia'): 'cars/skoda-octavia.jpg',
}


def _promos():
    today = timezone.localdate()
    return [
        ('AUTUMN15', 'Осенняя скидка 15% на любой класс', 15, True, today - timedelta(days=20), today + timedelta(days=40)),
        ('WEEKEND10', 'Скидка 10% при аренде на выходные', 10, True, today - timedelta(days=10), today + timedelta(days=60)),
        ('NEWCLIENT5', 'Скидка 5% для новых клиентов', 5, True, today - timedelta(days=100), today + timedelta(days=200)),
        ('SUMMER2026', 'Летняя акция (завершена)', 20, True, today - timedelta(days=150), today - timedelta(days=45)),
        ('NY2026', 'Новогодние скидки (отключён)', 25, False, today - timedelta(days=300), today + timedelta(days=30)),
    ]


def _attach(field_file, relative_path):
    """Сохраняет картинку из static/seed в ImageField, если поле ещё пустое."""
    if field_file:
        return False
    path = SEED_DIR / relative_path
    if not path.exists():
        logger.warning('seed: нет файла %s', path)
        return False
    field_file.save(path.name, ContentFile(path.read_bytes()), save=True)
    return True


class Command(BaseCommand):
    help = 'Заполняет базу демонстрационными данными для ЛР1 (партнёры, о компании, новости, контакты и т.д.).'

    def handle(self, *args, **options):
        counts = {}

        # Партнёры
        created = 0
        for order, (name, website, description, logo) in enumerate(PARTNERS, start=1):
            partner, was_created = Partner.objects.get_or_create(
                name=name, defaults={'website': website, 'description': description, 'order': order}
            )
            created += was_created
            _attach(partner.logo, logo)
        counts['партнёры'] = created

        # О компании (синглтон) + история
        company = CompanyInfo.objects.first()
        company_created = company is None
        if company is None:
            company = CompanyInfo(text=COMPANY_TEXT, requisites=COMPANY_REQUISITES, certificate=COMPANY_CERTIFICATE)
            company.save()
        else:
            changed = False
            if not company.certificate:
                company.certificate, changed = COMPANY_CERTIFICATE, True
            if not company.requisites:
                company.requisites, changed = COMPANY_REQUISITES, True
            if changed:
                company.save()
        _attach(company.logo, 'company/logo.png')
        if not company.history.exists():
            CompanyHistory.objects.bulk_create(
                [CompanyHistory(company_info=company, year=year, description=text) for year, text in COMPANY_HISTORY]
            )
        counts['о компании'] = int(company_created)

        # Сотрудники
        created = 0
        for last, first, patronymic, position, description, phone, email, birth, photo, order in EMPLOYEES:
            employee, was_created = Employee.objects.get_or_create(
                last_name=last, first_name=first,
                defaults=dict(patronymic=patronymic, position=position, description=description,
                              phone=phone, email=email, birth_date=birth, order=order),
            )
            created += was_created
            _attach(employee.photo, photo)
        counts['сотрудники'] = created

        # Новости
        created = 0
        for title, summary, content, image, days_ago in NEWS:
            article, was_created = Article.objects.get_or_create(
                title=title,
                defaults=dict(summary=summary, content=content, is_published=True,
                              published_at=timezone.now() - timedelta(days=days_ago)),
            )
            created += was_created
            _attach(article.image, image)
        counts['новости'] = created

        # Вопросы и ответы (дата добавления — auto_now_add, поэтому правим через update)
        created = 0
        for question, answer, days_ago in FAQS:
            faq, was_created = FAQ.objects.get_or_create(question=question, defaults={'answer': answer})
            if was_created:
                FAQ.objects.filter(pk=faq.pk).update(date_added=timezone.localdate() - timedelta(days=days_ago))
            created += was_created
        counts['вопросы и ответы'] = created

        # Вакансии
        created = 0
        for title, description, is_active in VACANCIES:
            _, was_created = Vacancy.objects.get_or_create(
                title=title, defaults={'description': description, 'is_active': is_active}
            )
            created += was_created
        counts['вакансии'] = created

        # Отзывы
        created = 0
        for name, rating, text in REVIEWS:
            _, was_created = Review.objects.get_or_create(
                name=name, text=text, defaults={'rating': rating, 'is_approved': True}
            )
            created += was_created
        counts['отзывы'] = created

        # Промокоды
        created = 0
        for code, description, pct, is_active, valid_from, valid_to in _promos():
            _, was_created = PromoCode.objects.get_or_create(
                code=code,
                defaults=dict(description=description, discount_pct=pct, is_active=is_active,
                              valid_from=valid_from, valid_to=valid_to),
            )
            created += was_created
        counts['промокоды'] = created

        # Фотографии автомобилей каталога (только там, где фото ещё нет)
        attached = 0
        for car in Car.objects.select_related('car_model'):
            relative = CAR_PHOTOS.get((car.car_model.brand, car.car_model.model_name))
            if relative and _attach(car.photo, relative):
                attached += 1
        counts['фото автомобилей'] = attached

        for label, number in counts.items():
            self.stdout.write(f'  {label}: добавлено {number}')
        self.stdout.write(self.style.SUCCESS('Демонстрационные данные для ЛР1 готовы.'))
