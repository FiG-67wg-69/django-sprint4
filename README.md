# Блогикум

Учебный проект четвёртого спринта на Python 3.12 и Django 5.1.1.
В блоге можно публиковать записи с изображениями, назначать время
публикации, оставлять комментарии и редактировать профиль.

## Запуск

Выполните команды из корня репозитория в Git Bash на Windows.

```bash
py -3.12 -m venv venv
source venv/Scripts/activate
python -m pip install -r requirements.txt
python blogicum/manage.py migrate
python blogicum/manage.py createsuperuser
python blogicum/manage.py runserver
```

В Linux и macOS для первых двух шагов используйте
`python3.12 -m venv venv` и `source venv/bin/activate`.

Откройте [главную страницу](http://127.0.0.1:8000/).
Перед созданием первой публикации добавьте категорию через
[панель администратора](http://127.0.0.1:8000/admin/).
Местоположение указывать необязательно.

## Возможности

- Регистрация, вход, смена и восстановление пароля доступны в разделе `/auth/`
  по адресам `registration/`, `login/`, `password_change/` и `password_reset/`.
- На странице `/profile/<username>/` автор видит и свои отложенные записи.
  Остальные посетители видят только опубликованные записи открытых категорий.
- В ленте, профиле и категориях выводится по 10 записей на страницу.
- Авторы могут редактировать и удалять свои записи и комментарии.
  Удаление выполняется после подтверждения.

## Локальные настройки

SQLite, загруженные изображения и письма хранятся в `blogicum/db.sqlite3`,
`blogicum/media/` и `blogicum/sent_emails/`. Письма остаются на диске.
Эти данные исключены из Git.

По умолчанию проект работает в режиме разработки. Для просмотра страниц
ошибок 404 и 500 задайте `DJANGO_DEBUG=0`. Переменная `DJANGO_ALLOWED_HOSTS`
принимает список хостов через запятую. Чтобы сессии и ссылки сброса пароля
сохраняли силу после перезапуска, задайте постоянный `DJANGO_SECRET_KEY`
в окружении. Иначе при каждом запуске создаётся новый ключ.

## Проверка

```bash
python blogicum/manage.py check
python blogicum/manage.py makemigrations --check --dry-run
python -m pytest
python blogicum/manage.py test blog
python -m flake8 blogicum
```
