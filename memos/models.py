from django.db import models
from django.contrib.auth.models import User

class Ambito(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ambitos')
    nombre = models.CharField(max_length=50)
    slug = models.SlugField(max_length=50)
    icono = models.CharField(max_length=5, default='🟣')
    color_fondo = models.CharField(max_length=20, default='#f3e6fa')
    color_texto = models.CharField(max_length=20, default='#400085') # Color del texto
    def __str__(self):
        return f"{self.icono} {self.nombre} ({self.usuario.username})"


class Memo(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='memos')
    ambito = models.ForeignKey(Ambito, on_delete=models.CASCADE, related_name='memos', null=True, blank=True)
    titulo = models.CharField(max_length=255)
    fecha = models.DateField() 
    completado = models.BooleanField(default=False)
    creado_el = models.DateTimeField(auto_now_add=True)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['fecha', '-creado_el']

    def __str__(self):
        return self.titulo 