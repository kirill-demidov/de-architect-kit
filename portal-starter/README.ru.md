# Стартовый BI-портал

[English](README.md) · **Русский**

Минимальный рабочий хост для отчётов: один вход, один каталог, доступ закрыт по умолчанию. Правила и порядок работы описаны в скиле `.claude/skills/de-bi-portal/SKILL.md`.

## Запуск на своём компьютере

**Mac и Linux**

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
python dev_server.py                                  # http://127.0.0.1:8080
DEV_USER=analyst@example.com python dev_server.py     # другой человек, другой каталог
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python dev_server.py                     # http://127.0.0.1:8080
$env:DEV_USER = "analyst@example.com"                  # другой человек, другой каталог
.venv\Scripts\python dev_server.py
Remove-Item Env:DEV_USER
```

`dev_server.py` подставляет выдуманного пользователя. Он слушает только ваш компьютер и не попадает в Docker-образ.

## Что заменить своим

| Где | Что |
|---|---|
| `portal_host/warehouse.py` | драйвер вашего хранилища вместо демо-базы SQLite |
| `portal_host/access.py`, класс `GroupFile` | ваша служба каталогов: Entra ID, Google Groups, Okta, LDAP |
| `access_policies.yaml`, `groups.yaml` | ваши уровни доступа |
| `registry.json`, `dashboards/`, `reports/` | ваши отчёты вместо примеров |

## Запуск в контейнере

Перед порталом должен стоять прокси, который проверяет вход и передаёт **подписанный** JWT. Без обязательных переменных портал не стартует:

| Переменная | Что это |
|---|---|
| `AUTH_JWT_HEADER` | заголовок с токеном, например `Authorization`, `Cf-Access-Jwt-Assertion`, `X-Goog-IAP-JWT-Assertion` |
| `AUTH_JWKS_URL` | адрес открытых ключей прокси |
| `AUTH_JWT_AUDIENCE` | для кого выпущен токен |
| `AUTH_JWT_ISSUER` | кто выпустил токен |
| `AUTH_JWT_ALGORITHMS` | необязательно, по умолчанию `RS256,ES256` |
| `AUTH_EMAIL_CLAIM` | необязательно, по умолчанию `email` |
| `AUTH_LOGOUT_URL` | необязательно, адрес выхода |

Балансировщик AWS (ALB) отдаёт ключи не в формате JWKS. Для него нужна своя функция получения ключа в `portal_host/auth.py`.

## Ограничения

- На Windows и Mac портал запускается только для разработки. Людям его открывайте из Linux-контейнера: Windows по-своему читает имена файлов, и правила доступа по адресу там не проверялись.
- WebSocket-соединения портал закрывает: проверки доступа для них нет.
- События `startup` и `lifespan` внутри отчётов не срабатывают. Клиентов создавайте при первом обращении.
- Портал читает данные от своего имени, поэтому `access_policies.yaml` — единственная защита между человеком и данными отчёта.
