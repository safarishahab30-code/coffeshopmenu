from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("orders", "0012_alter_waitercall_options_and_more")]

    operations = [
        migrations.CreateModel(
            name="Customer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("first_name", models.CharField(max_length=50)),
                ("last_name", models.CharField(blank=True, max_length=50)),
                ("phone", models.CharField(max_length=15, unique=True)),
                ("order_count", models.PositiveIntegerField(default=0)),
                ("total_spent", models.PositiveBigIntegerField(default=0)),
                ("first_order_at", models.DateTimeField(blank=True, null=True)),
                ("last_order_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-last_order_at", "-created_at"], "verbose_name": "مشتری باشگاه مشتریان", "verbose_name_plural": "باشگاه مشتریان"},
        ),
        migrations.AddField(
            model_name="order",
            name="customer",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="orders", to="orders.customer", verbose_name="مشتری"),
        ),
    ]
