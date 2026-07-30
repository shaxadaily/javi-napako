from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('prijava/', views.prijava_search, name='prijava_search'),
    path('prijava/<slug:code>/', views.prijava_oprema, name='prijava_oprema'),
    path('prijava/<slug:code>/hvala/', views.prijava_hvala, name='prijava_hvala'),

    path('nadzorna-plosca/', views.nadzorna_plosca, name='nadzorna_plosca'),
    path('nadzorna-plosca/nadstropje/<int:floor_id>/', views.nadzorna_plosca, name='nadzorna_plosca_nadstropje'),
    path('nadzorna-plosca/prijava/<int:pk>/resi/', views.resi_prijavo, name='resi_prijavo'),
    path('za-popraviti/', views.za_popraviti, name='za_popraviti'),

    path('oprema/', views.oprema_seznam, name='oprema_seznam'),
    path('oprema/<int:pk>/izbrisi/', views.oprema_izbrisi, name='oprema_izbrisi'),

    path('nadstropja/', views.nadstropja, name='nadstropja'),
    path('nadstropja/<int:pk>/izbrisi/', views.nadstropje_izbrisi, name='nadstropje_izbrisi'),
    path('nadstropja/<int:floor_id>/sobe/', views.sobe_konstruktor, name='sobe_konstruktor'),
    path('sobe/<int:pk>/izbrisi/', views.soba_izbrisi, name='soba_izbrisi'),
    path('sobe/<int:pk>/premakni/', views.soba_premakni, name='soba_premakni'),
]
