"""Собирает коллекцию Postman v2.1 и окружение из spec.py.
Запуск из корня проекта:  python qa/postman/build_collection.py
Импорт в Postman: Import -> rentcar.postman_collection.json и rentcar.postman_environment.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec  # noqa: E402

OUT = Path(__file__).resolve().parent


def js(value):
    return json.dumps(value, ensure_ascii=False)


def script_for(test):
    kind = test[0]
    if kind == 'status':
        return f'pm.test("Код ответа {test[1]}", () => pm.response.to.have.status({test[1]}));'
    if kind == 'status_in':
        return f'pm.test("Код ответа из {test[1]}", () => pm.expect({js(test[1])}).to.include(pm.response.code));'
    if kind == 'has':
        return f'pm.test("Тело содержит «{test[1]}»", () => pm.expect(pm.response.text()).to.include({js(test[1])}));'
    if kind == 'not_has':
        return f'pm.test("Тело не содержит «{test[1]}»", () => pm.expect(pm.response.text()).to.not.include({js(test[1])}));'
    if kind == 'header_re':
        return (f'pm.test("Заголовок {test[1]} ~ /{test[2]}/", () => '
                f'pm.expect(pm.response.headers.get({js(test[1])}) || "").to.match(new RegExp({js(test[2])})));')
    if kind == 'header_not_re':
        return (f'pm.test("Заголовок {test[1]} !~ /{test[2]}/", () => '
                f'pm.expect(pm.response.headers.get({js(test[1])}) || "").to.not.match(new RegExp({js(test[2])})));')
    if kind == 'ctype':
        return (f'pm.test("Content-Type содержит {test[1]}", () => '
                f'pm.expect(pm.response.headers.get("Content-Type") || "").to.include({js(test[1])}));')
    if kind == 'cookie_set':
        return f'pm.test("Установлена cookie {test[1]}", () => pm.expect(pm.cookies.has({js(test[1])})).to.be.true);'
    if kind == 'json_eq':
        return f'pm.test("JSON: {test[1]} = {test[2]}", () => pm.expect(_.get(pm.response.json(), {js(test[1])})).to.eql({js(test[2])}));'
    if kind == 'json_has':
        return f'pm.test("JSON содержит текст «{test[1]}»", () => pm.expect(JSON.stringify(pm.response.json())).to.include({js(test[1])}));'
    if kind == 'json_array':
        return f'pm.test("JSON: {test[1]} — массив", () => pm.expect(_.get(pm.response.json(), {js(test[1])})).to.be.an("array"));'
    if kind == 'json_has_key':
        return f'pm.test("JSON содержит {test[1]}", () => pm.expect(_.get(pm.response.json(), {js(test[1])})).to.exist);'
    if kind == 'time_lt':
        return f'pm.test("Время ответа < {test[1]} мс", () => pm.expect(pm.response.responseTime).to.be.below({test[1]}));'
    if kind == 'set_var':
        return (f'pm.test("Связывание: {test[1]} из тела ответа", () => {{ const m = pm.response.text().match(new RegExp({js(test[2])})); '
                f'pm.expect(m, "значение найдено").to.not.be.null; pm.collectionVariables.set({js(test[1])}, m[1]); }});')
    if kind == 'set_var_json':
        return (f'pm.test("Связывание: {test[1]} из JSON", () => {{ const v = _.get(pm.response.json(), {js(test[2])}); '
                f'pm.expect(v).to.exist; pm.collectionVariables.set({js(test[1])}, String(v)); }});')
    raise ValueError(kind)


def make_item(r):
    headers = [{'key': 'Referer', 'value': '{{base_url}}/'}]
    if r['method'] == 'POST' and not r.get('no_csrf'):
        headers.append({'key': 'X-CSRFToken', 'value': '{{csrf}}'})
    request = {'method': r['method'], 'header': headers,
               'url': {'raw': '{{base_url}}' + r['path'], 'host': ['{{base_url}}'], 'path': r['path'].split('?')[0].split('/')[1:],      # пустой последний элемент = слэш в конце URL
                       'query': [{'key': k, 'value': v} for k, v in
                                 (pair.split('=', 1) for pair in (r['path'].split('?', 1)[1].split('&') if '?' in r['path'] else []))]}}
    if r.get('json') is not None:
        headers.append({'key': 'Content-Type', 'value': 'application/json'})
        request['body'] = {'mode': 'raw', 'raw': json.dumps(r['json'], ensure_ascii=False), 'options': {'raw': {'language': 'json'}}}
    elif r.get('form') is not None:
        request['body'] = {'mode': 'urlencoded', 'urlencoded': [{'key': k, 'value': v} for k, v in r['form'].items()]}
    item = {'name': f"{r['id']} {r['name']}", 'request': request,
            'event': [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': [script_for(t) for t in r['tests']]}}]}
    if r.get('follow') is False:
        item['protocolProfileBehavior'] = {'followRedirects': False}
    return item


def main():
    collection = {
        'info': {'name': 'RentCar API (ЛР по тестированию)', 'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
                 'description': 'Проверки всех эндпоинтов из вариантов использования: позитивные, негативные, права доступа, связывание запросов.'},
        'event': [{'listen': 'prerequest', 'script': {'type': 'text/javascript', 'exec': [
            "pm.collectionVariables.set('today', new Date().toISOString().slice(0, 10));",
            "const t = pm.cookies.get('csrftoken'); if (t) { pm.collectionVariables.set('csrf', t); }"]}},
                  {'listen': 'test', 'script': {'type': 'text/javascript', 'exec': [
                      "const t = pm.cookies.get('csrftoken'); if (t) { pm.collectionVariables.set('csrf', t); }"]}}],
        'variable': [{'key': 'csrf', 'value': ''}, {'key': 'car_id', 'value': '1'}, {'key': 'rental_id', 'value': '1'},
                     {'key': 'new_id', 'value': ''}, {'key': 'today', 'value': ''}],
        'item': [{'name': name, 'item': [make_item(r) for r in requests]} for name, requests in spec.FOLDERS],
    }
    environment = {'name': 'RentCar local', '_postman_variable_scope': 'environment',
                   'values': [{'key': 'base_url', 'value': 'http://127.0.0.1:8000', 'enabled': True}]}
    (OUT / 'rentcar.postman_collection.json').write_text(json.dumps(collection, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT / 'rentcar.postman_environment.json').write_text(json.dumps(environment, ensure_ascii=False, indent=2), encoding='utf-8')
    total = sum(len(r) for _, r in spec.FOLDERS)
    print(f'ok: {total} запросов, {sum(len(x["tests"]) for _, rs in spec.FOLDERS for x in rs)} проверок')


if __name__ == '__main__':
    main()
