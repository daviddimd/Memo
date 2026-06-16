from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_vista, name='login'),
    path('logout/', views.logout_vista, name='logout'),
    path('ajustes/', views.ajustes, name='ajustes'),
    path('calendario/', views.calendario, name='calendario'),
    path('ambito/<slug:slug>/', views.ver_ambito, name='ver_ambito'),
    path('ambito/<slug:slug>/crear/', views.crear_memo_async, name='crear_memo'),
    path('memo/<int:memo_id>/toggle/', views.toggle_memo, name='toggle_memo'),
    path('memo/<int:memo_id>/eliminar/', views.eliminar_memo_async, name='eliminar_memo'),
    path('modo/<str:modo_nombre>/', views.cambiar_modo, name='cambiar_modo'),
    path('memo/<int:memo_id>/', views.detalle_memo, name='detalle_memo'),
]
