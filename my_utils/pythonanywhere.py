"""
WSGI code:

import os
import sys
from decouple import config

# Nurodome kelia i projekto kataloga
path = '/home/exxpress/Skaps_django_project'
if path not in sys.path:
    sys.path.append(path)

# Irasome, kuriuos kintamuosius naudojame
# config('SECRET_KEY')

# Nurodome nustatymu faila
os.environ['DJANGO_SETTINGS_MODULE'] = 'skaps_project.settings'

# Paleidziame Django programele
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()

"""

"""
statc files:

/home/exxpress/Skaps_django_project/static_files
"""

"""
virtualenv:

/home/exxpress/.virtualenvs/my-django-env

"""

"""
Code:
What your site is running.

Source code:
/home/exxpress/Skaps_django_project/

Go to directory
Working directory:
/home/exxpress/

Go to directory
WSGI configuration file:/var/www/exxpress_pythonanywhere_com_wsgi.py
Python version:
3.10
"""
