from django.db import migrations


def seed_plans(apps, schema_editor):
    Plan = apps.get_model('gym', 'MembershipPlan')
    for months, label in [(1, 'Monthly'), (3, '3 Months'), (6, '6 Months'), (12, 'Yearly')]:
        Plan.objects.using(schema_editor.connection.alias).get_or_create(months=months, defaults={'label': label})


class Migration(migrations.Migration):
    dependencies = [('gym', '0002_membershipplan_membership')]
    operations = [migrations.RunPython(seed_plans, migrations.RunPython.noop)]
