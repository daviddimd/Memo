import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Ambito, Memo
from datetime import date
import calendar
def login_vista(request):
    if request.user.is_authenticated:
        return redirect('home')
    error = None
    if request.method == 'POST':
        usuario_input = request.POST.get('username')
        clave_input = request.POST.get('password')
        user = authenticate(request, username=usuario_input, password=clave_input)
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            error = "Credenciales incorrectas"
    return render(request, 'login.html', {'error': error})

@login_required
def home(request):
    if request.method == 'POST':
        titulo_memo = request.POST.get('titulo')
        descripcion_memo = request.POST.get('descripcion')
        fecha_memo = request.POST.get('fecha')
        ambito_id = request.POST.get('ambito')
        es_audio = request.POST.get('es_audio') == 'true'
        
        if titulo_memo and ambito_id:
            ambito = get_object_or_404(Ambito, id=ambito_id, usuario=request.user)
            fecha_final = fecha_memo if fecha_memo else date.today()
            final_title = f"🎙️ {titulo_memo}" if es_audio else titulo_memo
            
            Memo.objects.create(
                usuario=request.user, 
                ambito=ambito, 
                titulo=final_title, 
                descripcion=descripcion_memo, 
                fecha=fecha_final
            )
            return redirect('home')

    modo = request.session.get('modo_activo', 'normal')
    ambitos = Ambito.objects.filter(usuario=request.user)
    memos_base = Memo.objects.filter(usuario=request.user)
    if modo == 'estudio':
        ambitos = ambitos.filter(slug='academic')
        memos_base = memos_base.filter(ambito__slug='academic')
    elif modo == 'externo':
        ambitos = ambitos.exclude(slug='academic')
        memos_base = memos_base.exclude(ambito__slug='academic')
    query_pendientes = memos_base.filter(fecha__gte=date.today(), completado=False).order_by('fecha')
    memos_proximos = []
    hoy = date.today()
    
    for memo in query_pendientes[:3]:
        dias_restantes = (memo.fecha - hoy).days
        if dias_restantes == 0:
            etiqueta = "Hoy"
            color = "#ff453a"
        elif dias_restantes == 1:
            etiqueta = "Mañana"
            color = "#ff9500"
        else:
            etiqueta = f"Faltan {dias_restantes} días"
            color = "#8e8e93"
            
        memos_proximos.append({
            'id': memo.id,
            'titulo': memo.titulo,
            'descripcion': memo.descripcion,
            'ambito': memo.ambito,
            'completado': memo.completado,
            'tiempo_restante': etiqueta,
            'color_tiempo': color
        })
    query_completados = memos_base.filter(completado=True).order_by('-fecha')
    memos_completados = []
    
    for memo in query_completados[:3]:
        memos_completados.append({
            'id': memo.id,
            'titulo': memo.titulo,
            'descripcion': memo.descripcion,
            'ambito': memo.ambito,
            'completado': memo.completado,
            'fecha_finalizado': memo.fecha.strftime('%d/%m')
        })

    context = {
        'ambitos': ambitos, 
        'memos_proximos': memos_proximos,
        'memos_completados': memos_completados,
        'modo_activo': modo
    }
    return render(request, 'home.html', context)

@login_required
def cambiar_modo(request, modo_nombre):
    if modo_nombre in ['normal', 'estudio', 'externo']:
        request.session['modo_activo'] = modo_nombre
    return redirect('ajustes')

@login_required
def ver_ambito(request, slug):
    ambito = get_object_or_404(Ambito, slug=slug, usuario=request.user)
    memos = Memo.objects.filter(ambito=ambito, usuario=request.user)
    context = {'ambito': ambito, 'memos': memos}
    return render(request, 'ambito.html', context)

@login_required
def crear_memo_async(request, slug):
    if request.method == 'POST':
        ambito = get_object_or_404(Ambito, slug=slug, usuario=request.user)
        titulo_memo = request.POST.get('titulo')
        fecha_memo = request.POST.get('fecha')
        if titulo_memo:
            fecha_final = fecha_memo if fecha_memo else date.today()
            memo = Memo.objects.create(
                usuario=request.user,
                ambito=ambito,
                titulo=titulo_memo,
                fecha=fecha_final
            )
            return JsonResponse({
                'status': 'success',
                'id': memo.id,
                'titulo': memo.titulo,
                'fecha': memo.fecha.strftime('%d de %B')
            })
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def toggle_memo(request, memo_id):
    if request.method == 'POST':
        memo = get_object_or_404(Memo, id=memo_id, usuario=request.user)
        memo.completado = not memo.completado
        memo.save()
        return JsonResponse({'status': 'success', 'completado': memo.completado})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def eliminar_memo_async(request, memo_id):
    if request.method == 'POST':
        memo = get_object_or_404(Memo, id=memo_id, usuario=request.user)
        memo.delete()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def calendario(request):
    try:
        mes_param = int(request.GET.get('mes', date.today().month))
        anio_param = int(request.GET.get('anio', date.today().year))
    except ValueError:
        mes_param = date.today().month
        anio_param = date.today().year

    dia_param = request.GET.get('dia', str(date.today().day))
    modo = request.session.get('modo_activo', 'normal')
    
    memos_usuario = Memo.objects.filter(usuario=request.user)
    if modo == 'estudio':
        memos_usuario = memos_usuario.filter(ambito__slug='academic')
    elif modo == 'externo':
        memos_usuario = memos_usuario.exclude(ambito__slug='academic')

    cal = calendar.Calendar(firstweekday=0)
    dias_del_mes = cal.itermonthdays(anio_param, mes_param)
    
    dias_mes = []
    for dia_num in dias_del_mes:
        if dia_num == 0:
            dias_mes.append({'numero': '', 'tiene_eventos': False, 'seleccionado': False})
        else:
            fecha_busqueda = date(anio_param, mes_param, dia_num)
            tiene_eventos = memos_usuario.filter(fecha=fecha_busqueda).exists()
            seleccionado = (str(dia_num) == dia_param)
            dias_mes.append({'numero': dia_num, 'tiene_eventos': tiene_eventos, 'seleccionado': seleccionado})
        
    try:
        fecha_seleccionada = date(anio_param, mes_param, int(dia_param))
    except ValueError:
        fecha_seleccionada = date(anio_param, mes_param, 1)
        dia_param = "1"
        
    memos_dia = memos_usuario.filter(fecha=fecha_seleccionada)
    
    meses_nombres = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    nombre_mes_actual = meses_nombres[mes_param - 1]

    prev_mes = mes_param - 1 if mes_param > 1 else 12
    prev_anio = anio_param if mes_param > 1 else anio_param - 1
    next_mes = mes_param + 1 if mes_param < 12 else 1
    next_anio = anio_param if mes_param < 12 else anio_param + 1
    
    context = {
        'dias_mes': dias_mes, 
        'dia_seleccionado': dia_param, 
        'memos_dia': memos_dia,
        'nombre_mes': nombre_mes_actual,
        'mes_actual': mes_param,
        'anio_actual': anio_param,
        'prev_mes': prev_mes,
        'prev_anio': prev_anio,
        'next_mes': next_mes,
        'next_anio': next_anio,
    }
    return render(request, 'calendar.html', context)
@login_required
def ajustes(request):
    return render(request, 'ajustes.html')

def logout_vista(request):
    logout(request)
    return redirect('login')

@login_required
def detalle_memo(request, memo_id):
    memo = get_object_or_404(Memo, id=memo_id, usuario=request.user)
    
    if request.method == 'POST':
        nueva_descripcion = request.POST.get('descripcion')
        memo.descripcion = nueva_descripcion
        memo.save()
        return redirect('detalle_memo', memo_id=memo.id)
        
    hoy = date.today()
    dias_restantes = (memo.fecha - hoy).days
    
    if dias_restantes == 0:
        tiempo_restante = "Hoy"
    elif dias_restantes == 1:
        tiempo_restante = "Mañana"
    elif dias_restantes < 0:
        tiempo_restante = f"Venció hace {abs(dias_restantes)} días"
    else:
        tiempo_restante = f"Faltan {dias_restantes} días"
        
    context = {
        'memo': memo,
        'tiempo_restante': tiempo_restante
    }
    return render(request, 'detalle_memo.html', context)