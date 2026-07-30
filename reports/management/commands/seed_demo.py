from django.core.management.base import BaseCommand
from reports.models import Service, Category, Floor, Room, Equipment, Report


class Command(BaseCommand):
    help = 'Napolni bazo z demonstracijskimi podatki (nadstropja, sobe, službe, oprema, prijave).'

    def handle(self, *args, **options):
        av, _ = Service.objects.get_or_create(name='AV podpora', defaults={'email': 'av-podpora@fri.uni-lj.si'})
        infra, _ = Service.objects.get_or_create(name='Računalniška služba', defaults={'email': 'infra@fri.uni-lj.si'})
        net, _ = Service.objects.get_or_create(name='Omrežna služba', defaults={'email': 'omrezje@fri.uni-lj.si'})
        hisnik, _ = Service.objects.get_or_create(name='Hišniška služba', defaults={'email': 'vzdrzevanje@fri.uni-lj.si'})
        tajnistvo, _ = Service.objects.get_or_create(name='Tajništvo', defaults={'email': 'tajnistvo@fri.uni-lj.si'})

        cat_proj, _ = Category.objects.get_or_create(name='Projektor', defaults={'service': av})
        cat_rac, _ = Category.objects.get_or_create(name='Računalnik', defaults={'service': infra})
        cat_net, _ = Category.objects.get_or_create(name='Omrežje', defaults={'service': net})
        cat_klima, _ = Category.objects.get_or_create(name='Klima / ogrevanje', defaults={'service': hisnik})
        cat_pohistvo, _ = Category.objects.get_or_create(name='Pohištvo', defaults={'service': hisnik})
        cat_drugo, _ = Category.objects.get_or_create(name='Drugo', defaults={'service': tajnistvo})

        pritlicje, _ = Floor.objects.get_or_create(name='Pritličje', defaults={'order': 0})
        nadstropje1, _ = Floor.objects.get_or_create(name='1. nadstropje', defaults={'order': 1})

        room_data = [
            ('P02', pritlicje, 60, 60, 220, 140),
            ('Avla', pritlicje, 60, 300, 780, 110),
            ('R2.01', nadstropje1, 420, 50, 220, 150),
            ('P24', nadstropje1, 680, 60, 180, 140),
        ]
        rooms = {}
        for name, floor, x, y, w, h in room_data:
            room, _ = Room.objects.get_or_create(
                floor=floor, name=name,
                defaults={'pos_x': x, 'pos_y': y, 'width': w, 'height': h},
            )
            rooms[name] = room

        equipment_data = [
            ('P02-PROJ', 'Projektor', rooms['P02'], cat_proj),
            ('P02-RAC01', 'Računalnik za predavatelja', rooms['P02'], cat_rac),
            ('R201-KLIMA', 'Klimatska naprava', rooms['R2.01'], cat_klima),
            ('R201-RAC12', 'Računalnik #12', rooms['R2.01'], cat_rac),
            ('AVLA-AP', 'Wi-Fi dostopna točka', rooms['Avla'], cat_net),
            ('AVLA-KLOP', 'Sedežna klop', rooms['Avla'], cat_pohistvo),
            ('P24-PROJ', 'Projektor', rooms['P24'], cat_proj),
        ]
        created = []
        for code, name, room, category in equipment_data:
            eq, was_created = Equipment.objects.get_or_create(
                code=code,
                defaults={'name': name, 'room': room, 'category': category},
            )
            if was_created:
                created.append(eq)

        if created:
            Report.objects.get_or_create(
                equipment=Equipment.objects.get(code='P02-PROJ'),
                description='Slika je zamegljena, verjetno umazana leča.',
                defaults={'status': Report.STATUS_ODPRTO},
            )
            Report.objects.get_or_create(
                equipment=Equipment.objects.get(code='R201-KLIMA'),
                description='Klima glasno brenči in ne hladi več.',
                defaults={'status': Report.STATUS_ODPRTO, 'contact_email': 'student@fri.si'},
            )

        self.stdout.write(self.style.SUCCESS(
            f'Pripravljenih {Floor.objects.count()} nadstropij, {Room.objects.count()} sob, '
            f'{Service.objects.count()} služb, {Category.objects.count()} kategorij, '
            f'{Equipment.objects.count()} kosov opreme, {Report.objects.count()} prijav.'
        ))
