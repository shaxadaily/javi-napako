from django.db import models
from django.urls import reverse
from django.utils import timezone


class Service(models.Model):
    """Odgovorna služba (npr. AV podpora, hišniška služba, omrežna služba)."""
    name = models.CharField('naziv', max_length=120)
    email = models.EmailField('e-pošta')

    class Meta:
        verbose_name = 'služba'
        verbose_name_plural = 'službe'
        ordering = ['name']

    def __str__(self):
        return self.name


class Category(models.Model):
    """Kategorija opreme, ki določa katera služba je zanjo pristojna."""
    name = models.CharField('naziv', max_length=80, unique=True)
    service = models.ForeignKey(
        Service, verbose_name='pristojna služba',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='categories',
    )

    class Meta:
        verbose_name = 'kategorija'
        verbose_name_plural = 'kategorije'
        ordering = ['name']

    def __str__(self):
        return self.name


class Floor(models.Model):
    """Nadstropje stavbe — vsako nadstropje ima svoj zemljevid s sobami."""
    name = models.CharField('naziv', max_length=80, help_text='npr. Pritličje, 1. nadstropje')
    order = models.IntegerField('vrstni red', default=0, help_text='Nižje število = prej prikazano v zavihkih.')

    class Meta:
        verbose_name = 'nadstropje'
        verbose_name_plural = 'nadstropja'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Room(models.Model):
    """Soba/prostor na zemljevidu nadstropja — pravokotnik z lego in velikostjo,
    narisan s 'konstruktorjem sob' (klik in vlečenje po zemljevidu)."""
    floor = models.ForeignKey(Floor, verbose_name='nadstropje', on_delete=models.CASCADE, related_name='rooms')
    name = models.CharField('naziv sobe', max_length=80, help_text='npr. P02, R2.01, Avla')
    pos_x = models.PositiveIntegerField('X')
    pos_y = models.PositiveIntegerField('Y')
    width = models.PositiveIntegerField('širina', default=160)
    height = models.PositiveIntegerField('višina', default=120)

    class Meta:
        verbose_name = 'soba'
        verbose_name_plural = 'sobe'
        ordering = ['floor', 'name']
        unique_together = ('floor', 'name')

    def __str__(self):
        return f'{self.name} ({self.floor.name})'

    @property
    def center_x(self):
        return self.pos_x + self.width // 2

    @property
    def center_y(self):
        return self.pos_y + self.height // 2


class Equipment(models.Model):
    """Kos opreme, ki dobi nalepko z QR kodo, znotraj določene sobe."""
    code = models.SlugField('oznaka', max_length=40, unique=True,
                             help_text='Kratka enolična oznaka, npr. P02-PROJ. Uporabljena je v URL-ju QR kode.')
    name = models.CharField('ime', max_length=150)
    room = models.ForeignKey(
        Room, verbose_name='prostor',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='equipment',
    )
    category = models.ForeignKey(
        Category, verbose_name='kategorija',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='equipment',
    )
    created_at = models.DateTimeField('dodano', auto_now_add=True)

    class Meta:
        verbose_name = 'oprema'
        verbose_name_plural = 'oprema'
        ordering = ['room__name', 'name']

    def __str__(self):
        return f'{self.name} ({self.code})'

    def get_absolute_report_url(self):
        return reverse('prijava_oprema', args=[self.code])

    @property
    def has_open_report(self):
        return self.reports.filter(status=Report.STATUS_ODPRTO).exists()

    @property
    def open_reports_count(self):
        return self.reports.filter(status=Report.STATUS_ODPRTO).count()


class Report(models.Model):
    """Prijava napake za posamezen kos opreme."""
    STATUS_ODPRTO = 'odprto'
    STATUS_RESENO = 'reseno'
    STATUS_CHOICES = [
        (STATUS_ODPRTO, 'Odprto'),
        (STATUS_RESENO, 'Rešeno'),
    ]

    equipment = models.ForeignKey(
        Equipment, verbose_name='oprema',
        on_delete=models.CASCADE, related_name='reports',
    )
    description = models.TextField('opis napake')
    photo = models.ImageField('fotografija', upload_to='prijave/%Y/%m/', blank=True, null=True,
                               help_text='Neobvezno — fotografija težave.')
    contact_email = models.EmailField('kontaktna e-pošta', blank=True)
    status = models.CharField('stanje', max_length=10, choices=STATUS_CHOICES, default=STATUS_ODPRTO)
    created_at = models.DateTimeField('prijavljeno', auto_now_add=True)
    resolved_at = models.DateTimeField('rešeno', null=True, blank=True)

    class Meta:
        verbose_name = 'prijava'
        verbose_name_plural = 'prijave'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.equipment.code} — {self.get_status_display()}'

    def mark_resolved(self):
        self.status = self.STATUS_RESENO
        self.resolved_at = timezone.now()
        self.save(update_fields=['status', 'resolved_at'])
