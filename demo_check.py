import os
import sys
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
from django.conf import settings

temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
settings.DATABASES["default"]["NAME"] = Path(temp.name) / "demo.sqlite3"
import django
django.setup()
from django.core.management import call_command
from django.db import connections
from django.test import Client
from orders.models import MenuItem, MenuCategory, Order, WaiterCall

call_command("migrate", verbosity=0)
category = MenuCategory.objects.create(name="Coffee")
product = MenuItem.objects.create(category=category, name="Demo Latte", price=50000, is_featured=True)
if len(sys.argv) > 1:
    call_command("runserver", sys.argv[1], use_reloader=False)
    sys.exit()


def run(count, table):
    gate = Barrier(count, timeout=40)
    def customer(index):
        try:
            client = Client()
            assert client.get("/").status_code == 200
            assert client.post(f"/cart/add/{product.pk}/").status_code == 302
            assert client.get("/cart/create/").status_code == 200
            gate.wait()
            start = perf_counter()
            response = client.post("/cart/create/", {"first_name":str(index), "phone":"09120000000", "table_number":table})
            assert response.status_code == 200
            elapsed = perf_counter() - start
            assert client.post("/cart/api/call-waiter/", {"table_number":index % 10 + 1}).status_code == 200
            return elapsed
        except Exception as error:
            return repr(error)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(count) as pool:
        results = list(pool.map(customer, range(count)))
    times = sorted(value for value in results if isinstance(value, float))
    print(count, table, "errors", [value for value in results if isinstance(value, str)][:3],
          "orders", Order.objects.count(), "calls", WaiterCall.objects.count(),
          "checkout max", max(times, default=None), flush=True)
    assert len(times) == count and WaiterCall.objects.count() == count
    assert Order.objects.count() == (count if table == "takeaway" else 1)
    Order.objects.all().delete()
    WaiterCall.objects.all().delete()


run(30, "takeaway")
run(10, "1")
