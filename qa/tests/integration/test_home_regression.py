"""DEF-10: многострочный комментарий {# ... #} в Django-шаблоне печатался на главной странице (регрессионный тест)."""
import pytest

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


def test_home_page_does_not_leak_template_comments(client):
    # Act
    html = client.get('/').content.decode()
    # Assert
    assert '{#' not in html and '#}' not in html
    assert 'Вся анимация выполнена средствами CSS' not in html
