from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Q, Count, Avg, Min, Prefetch
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import ReportForm, EquipmentForm, FloorForm, RoomForm
from .models import Equipment, Report, Category, Floor, Room
from .qr import sticker_data_uri

# staff_member_required (from django.contrib.admin) always redirects to the
# Django admin's own login page, ignoring settings.LOGIN_URL. We want staff
# who hit a protected page while logged out to land on our own styled
# "Prijava osebja" page instead, so we define our own equivalent decorator.
staff_required = user_passes_test(lambda u: u.is_active and u.is_staff, login_url='login')


# ---------------------------------------------------------------------------
# Javne strani (ni potrebna prijava)
# ---------------------------------------------------------------------------

def home(request):
    context = {
        'active': 'home',
        'open_count': Report.objects.filter(status=Report.STATUS_ODPRTO).count(),
        'equipment_count': Equipment.objects.count(),
        'sample_code': Equipment.objects.order_by('id').values_list('code', flat=True).first(),
    }
    return render(request, 'reports/home.html', context)


def prijava_search(request):
    """Iskanje opreme, če uporabnik ni prišel prek QR kode z že znano opremo."""
    query = request.GET.get('q', '').strip()
    results = Equipment.objects.select_related('category', 'room', 'room__floor')
    if query:
        results = results.filter(
            Q(name__icontains=query) | Q(room__name__icontains=query) |
            Q(code__icontains=query) | Q(category__name__icontains=query)
        )
    else:
        results = results.none()
    return render(request, 'reports/prijava_search.html', {'active': 'prijava', 'query': query, 'results': results})


def prijava_oprema(request, code):
    """Obrazec za prijavo napake za točno določen kos opreme (cilj QR kode)."""
    equipment = get_object_or_404(
        Equipment.objects.select_related('category', 'category__service', 'room', 'room__floor'), code=code
    )
    open_reports = equipment.reports.filter(status=Report.STATUS_ODPRTO)

    if request.method == 'POST':
        form = ReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.equipment = equipment
            report.save()
            _notify_admin(equipment, report)
            messages.success(request, 'Prijava je bila uspešno oddana.')
            return redirect('prijava_hvala', code=equipment.code)
    else:
        form = ReportForm()

    service = equipment.category.service if equipment.category else None
    return render(request, 'reports/prijava_form.html', {
        'active': 'prijava',
        'equipment': equipment,
        'form': form,
        'open_reports': open_reports,
        'service': service,
    })


def _notify_admin(equipment, report):
    """Pošlje e-poštno obvestilo administratorju ob VSAKI novi prijavi
    napake, ne glede na kategorijo opreme. V razvoju (console email
    backend) se sporočilo samo izpiše v konzolo strežnika, namesto da bi
    se dejansko poslalo — glej README.md za nastavitev pravega SMTP-ja."""
    room_name = equipment.room.name if equipment.room else '—'
    service = equipment.category.service if equipment.category else None
    subject = f'Nova prijava napake — {equipment.name} ({room_name})'
    body = (
        f'Oprema: {equipment.name}\n'
        f'Oznaka: {equipment.code}\n'
        f'Prostor: {room_name}\n'
        f'Kategorija: {equipment.category.name if equipment.category else "—"}\n'
        f'Pristojna služba: {service.name if service else "—"}\n'
        f'Opis napake: {report.description}\n'
        f'Prijavljeno: {report.created_at:%d.%m.%Y %H:%M}\n'
        f'{"Priložena fotografija: da" if report.photo else ""}\n'
    )
    try:
        send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
            [settings.ADMIN_NOTIFICATION_EMAIL],
            fail_silently=False
        )
        print("EMAIL SENT")
    except Exception as e:
        print("EMAIL ERROR:", e)


def prijava_hvala(request, code):
    equipment = get_object_or_404(
        Equipment.objects.select_related('category', 'category__service', 'room'), code=code
    )
    service = equipment.category.service if equipment.category else None
    return render(request, 'reports/prijava_hvala.html', {'active': 'prijava', 'equipment': equipment, 'service': service})


# ---------------------------------------------------------------------------
# Strani za pristojne službe (zahtevana prijava osebja)
# ---------------------------------------------------------------------------

@staff_required
def za_popraviti(request):
    """Preprost, ploščat seznam VSE opreme, ki trenutno potrebuje popravilo
    — brez zemljevida, brez razvrščanja po nadstropjih. Če ima en kos opreme
    več odprtih prijav, so vse prikazane skupaj v enem razdelku, ne kot
    ločene vrstice. Oprema z najstarejšo čakajočo prijavo je na vrhu."""
    equipment_list = (
        Equipment.objects
        .filter(reports__status=Report.STATUS_ODPRTO)
        .select_related('room', 'room__floor', 'category', 'category__service')
        .annotate(oldest_open=Min('reports__created_at', filter=Q(reports__status=Report.STATUS_ODPRTO)))
        .prefetch_related(
            Prefetch(
                'reports',
                queryset=Report.objects.filter(status=Report.STATUS_ODPRTO).order_by('created_at'),
                to_attr='open_reports_list',
            )
        )
        .distinct()
        .order_by('oldest_open')
    )
    return render(request, 'reports/za_popraviti.html', {'active': 'za_popraviti', 'equipment_list': equipment_list})


@staff_required
def nadzorna_plosca(request, floor_id=None):
    floors = list(Floor.objects.all())
    if not floors:
        return render(request, 'reports/dashboard.html', {'active': 'dashboard', 'floors': [], 'active_floor': None})

    active_floor = get_object_or_404(Floor, pk=floor_id) if floor_id else floors[0]

    rooms = (
        Room.objects
        .filter(floor=active_floor)
        .annotate(
            total=Count('equipment', distinct=True),
            open_count=Count('equipment__reports', filter=Q(equipment__reports__status=Report.STATUS_ODPRTO), distinct=True),
        )
        .order_by('name')
    )

    equipment = (
        Equipment.objects
        .filter(room__floor=active_floor)
        .select_related('category', 'category__service', 'room')
        .prefetch_related('reports')
        .order_by('room__name', 'name')
    )

    open_reports_total = Report.objects.filter(status=Report.STATUS_ODPRTO).count()
    resolved_count = Report.objects.filter(status=Report.STATUS_RESENO).count()

    return render(request, 'reports/dashboard.html', {
        'active': 'dashboard',
        'floors': floors,
        'active_floor': active_floor,
        'rooms': rooms,
        'equipment': equipment,
        'open_reports_total': open_reports_total,
        'resolved_count': resolved_count,
    })


@staff_required
@require_POST
def resi_prijavo(request, pk):
    report = get_object_or_404(Report, pk=pk)
    report.mark_resolved()
    messages.success(request, f'Prijava za {report.equipment.name} je označena kot rešena.')
    referer = request.META.get('HTTP_REFERER')
    if referer and url_has_allowed_host_and_scheme(referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(referer)
    return redirect('nadzorna_plosca')


@staff_required
def oprema_seznam(request):
    sort = request.GET.get('sort', 'soba')
    if sort == 'novo':
        equipment = Equipment.objects.select_related('category', 'room', 'room__floor').order_by('-created_at')
    else:
        sort = 'soba'
        equipment = Equipment.objects.select_related('category', 'room', 'room__floor').order_by('room__name', '-created_at')

    if request.method == 'POST':
        form = EquipmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Oprema je dodana. Nalepka z QR kodo je pripravljena spodaj.')
            return redirect(f"{reverse('oprema_seznam')}?sort=novo")
    else:
        form = EquipmentForm()

    # Za vsak kos opreme takoj pripravimo tudi njegovo nalepko — celotno
    # sliko z QR kodo IN besedilom ("JAVI NAPAKO", ime, soba, oznaka) v
    # enem PNG-ju, da je ni treba iskati na ločeni strani in da je slika,
    # ki jo osebje prenese, dejansko popolna, natisljiva nalepka.
    equipment = list(equipment)
    for item in equipment:
        url = request.build_absolute_uri(item.get_absolute_report_url())
        room_label = item.room.name if item.room else ''
        item.qr = sticker_data_uri(url, item.name, room_label, item.code)

    return render(request, 'reports/oprema_seznam.html', {
        'active': 'oprema',
        'equipment': equipment,
        'form': form,
        'categories': Category.objects.all(),
        'has_rooms': Room.objects.exists(),
        'sort': sort,
    })


@staff_required
@require_POST
def oprema_izbrisi(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)
    equipment.delete()
    messages.success(request, 'Oprema je izbrisana.')
    return redirect('oprema_seznam')


# ---------------------------------------------------------------------------
# Konstruktor nadstropij in sob
# ---------------------------------------------------------------------------

@staff_required
def nadstropja(request):
    """Seznam nadstropij, dodajanje in brisanje."""
    floors = Floor.objects.all()
    if request.method == 'POST':
        form = FloorForm(request.POST)
        if form.is_valid():
            floor = form.save()
            messages.success(request, f'Nadstropje "{floor.name}" je dodano.')
            return redirect('sobe_konstruktor', floor_id=floor.pk)
    else:
        form = FloorForm(initial={'order': floors.count()})
    return render(request, 'reports/nadstropja.html', {'active': 'nadstropja', 'floors': floors, 'form': form})


@staff_required
@require_POST
def nadstropje_izbrisi(request, pk):
    floor = get_object_or_404(Floor, pk=pk)
    name = floor.name
    floor.delete()
    messages.success(request, f'Nadstropje "{name}" je izbrisano (skupaj z njegovimi sobami).')
    return redirect('nadstropja')


@staff_required
def sobe_konstruktor(request, floor_id):
    """Konstruktor sob: nariši pravokotnik s klikom in vlečenjem po zemljevidu,
    poimenuj sobo, shrani. Prikaže tudi seznam obstoječih sob za urejanje/brisanje."""
    floor = get_object_or_404(Floor, pk=floor_id)
    floors = Floor.objects.all()
    rooms = Room.objects.filter(floor=floor).order_by('name')

    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            room = form.save(commit=False)
            room.floor = floor
            room.save()
            messages.success(request, f'Soba "{room.name}" je dodana.')
            return redirect('sobe_konstruktor', floor_id=floor.pk)
    else:
        form = RoomForm()

    return render(request, 'reports/sobe_konstruktor.html', {
        'active': 'nadstropja',
        'floor': floor,
        'floors': floors,
        'rooms': rooms,
        'form': form,
    })


@staff_required
@require_POST
def soba_izbrisi(request, pk):
    room = get_object_or_404(Room, pk=pk)
    floor_id = room.floor_id
    name = room.name
    room.delete()
    messages.success(request, f'Soba "{name}" je izbrisana.')
    return redirect('sobe_konstruktor', floor_id=floor_id)


@staff_required
@require_POST
def soba_premakni(request, pk):
    """Shrani novo pozicijo in/ali velikost sobe po tem, ko jo je osebje
    povleklo ali povečalo/pomanjšalo na zemljevidu v konstruktorju. Kliče se
    prek fetch() iz JavaScripta, zato vrne JSON, ne cele strani."""
    room = get_object_or_404(Room, pk=pk)
    try:
        pos_x = int(request.POST.get('pos_x', room.pos_x))
        pos_y = int(request.POST.get('pos_y', room.pos_y))
        width = int(request.POST.get('width', room.width))
        height = int(request.POST.get('height', room.height))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Neveljavni podatki.'}, status=400)

    MIN_SIZE = 24
    width = max(MIN_SIZE, min(width, 880))
    height = max(MIN_SIZE, min(height, 440))
    pos_x = max(10, min(pos_x, 890 - width))
    pos_y = max(10, min(pos_y, 450 - height))

    room.pos_x = pos_x
    room.pos_y = pos_y
    room.width = width
    room.height = height
    room.save(update_fields=['pos_x', 'pos_y', 'width', 'height'])
    return JsonResponse({
        'ok': True, 'pos_x': room.pos_x, 'pos_y': room.pos_y,
        'width': room.width, 'height': room.height,
    })
