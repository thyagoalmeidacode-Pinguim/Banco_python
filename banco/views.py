from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from decimal import Decimal
from django.db import IntegrityError

from django.contrib.auth.models import User          # Modelo de usuário do Django
from django.contrib.auth import logout, authenticate, login  # Funções de autenticação

from .models import Cliente, Conta, Movimento
import random

# =============================================
# PÁGINA INICIAL
# =============================================
def index(request):
    return render(request, 'banco/home.html')


# =============================================
# ABRIR CONTA – Cria usuário, cliente e conta
# =============================================
def abrir_conta(request):
    if request.method == 'POST':
        nome = request.POST.get('nome')
        cpf = request.POST.get('cpf')
        email = request.POST.get('email')
        senha = request.POST.get('senha')          # Nome da variável corrigido

        # Remove pontos e traços do CPF para usar como username
        cpf_limpo = cpf.replace('.', '').replace('-', '').replace(' ', '')

        # Verifica se já existe um usuário com esse CPF
        if User.objects.filter(username=cpf_limpo).exists():
            messages.error(request, 'CPF já cadastrado! Use outro CPF ou acesse sua conta existente.')
            return render(request, 'banco/abrir_conta.html')

        try:
            # 1. Cria o usuário no Django (a senha é criptografada automaticamente)
            user = User.objects.create_user(
                username=cpf_limpo,
                email=email,
                password=senha,
                first_name=nome   # Opcional: guarda o nome no campo first_name
            )

            # 2. Cria o cliente vinculado a esse usuário
            cliente = Cliente.objects.create(nome=nome, user=user)

            # 3. Gera número da conta (5 dígitos, único)
            numero = str(random.randint(10000, 99999))
            while Conta.objects.filter(numero=numero).exists():
                numero = str(random.randint(10000, 99999))

            # 4. Cria a conta
            conta = Conta.objects.create(numero=numero, cliente=cliente)

            messages.success(request, f'Conta criada com sucesso! Seu número de conta é: {numero}')

            # 5. Faz login automático (evita que o usuário precise logar novamente)
            login(request, user)

            return redirect('conta', conta_id=conta.id)

        except IntegrityError:
            messages.error(request, 'Erro ao criar conta. CPF já existe!')
            return render(request, 'banco/abrir_conta.html')
        except Exception as e:
            messages.error(request, f'Erro ao criar conta: {str(e)}')
            return render(request, 'banco/abrir_conta.html')

    return render(request, 'banco/abrir_conta.html')


# =============================================
# PÁGINA DA CONTA – Exige login e permissão
# =============================================
def conta(request, conta_id):
    # Verifica se o usuário está logado
    if not request.user.is_authenticated:
        messages.warning(request, 'Por favor, faça login primeiro.')
        return redirect('acessar_conta')

    conta = get_object_or_404(Conta, id=conta_id)

    # Verifica se a conta pertence ao usuário logado
    if conta.cliente.user != request.user:
        messages.error(request, 'Você não tem permissão para acessar esta conta.')
        return redirect('acessar_conta')

    # Busca os 5 últimos movimentos
    movimentos = conta.movimento_set.all().order_by('-data')[:5]

    return render(request, 'banco/conta.html', {
        'conta': conta,
        'movimentos': movimentos
    })


# =============================================
# DEPOSITAR – Exige login e permissão
# =============================================
def depositar(request, conta_id):
    if not request.user.is_authenticated:
        messages.warning(request, 'Por favor, faça login primeiro.')
        return redirect('acessar_conta')

    conta = get_object_or_404(Conta, id=conta_id)

    if conta.cliente.user != request.user:
        messages.error(request, 'Você não tem permissão para esta conta.')
        return redirect('acessar_conta')

    if request.method == 'POST':
        try:
            valor = Decimal(request.POST.get('valor', '0'))
            if valor > 0:
                conta.depositar(valor)
                Movimento.objects.create(
                    conta=conta,
                    tipo='deposito',
                    valor=valor
                )
                messages.success(request, f'Depósito de R$ {valor:.2f} realizado!')
                return redirect('conta', conta_id=conta.id)
            else:
                messages.error(request, 'Valor inválido!')
        except:
            messages.error(request, 'Valor inválido!')

    return render(request, 'banco/depositar.html', {'conta': conta})


# =============================================
# SACAR – Exige login e permissão
# =============================================
def sacar(request, conta_id):
    if not request.user.is_authenticated:
        messages.warning(request, 'Por favor, faça login primeiro.')
        return redirect('acessar_conta')

    conta = get_object_or_404(Conta, id=conta_id)

    if conta.cliente.user != request.user:
        messages.error(request, 'Você não tem permissão para esta conta.')
        return redirect('acessar_conta')

    if request.method == 'POST':
        try:
            valor = Decimal(request.POST.get('valor', '0'))
            if valor > 0 and conta.sacar(valor):
                Movimento.objects.create(
                    conta=conta,
                    tipo='saque',
                    valor=valor
                )
                messages.success(request, f'Saque de R$ {valor:.2f} realizado!')
                return redirect('conta', conta_id=conta.id)
            else:
                messages.error(request, 'Saldo insuficiente ou valor inválido!')
        except:
            messages.error(request, 'Valor inválido!')

    return render(request, 'banco/sacar.html', {'conta': conta})


# =============================================
# ACESSAR CONTA (LOGIN)
# =============================================
def acessar_conta(request):
    # Se o usuário já estiver logado, redireciona direto para a conta
    if request.user.is_authenticated:
        try:
            cliente = request.user.cliente          # Relação OneToOne
            conta = Conta.objects.get(cliente=cliente)
            return redirect('conta', conta_id=conta.id)
        except (Cliente.DoesNotExist, Conta.DoesNotExist):
            # Se algo der errado, apenas continua para o login
            pass

    if request.method == 'POST':
        cpf = request.POST.get('cpf')
        senha = request.POST.get('senha')

        # Limpa o CPF
        cpf_limpo = cpf.replace('.', '').replace('-', '').replace(' ', '')

        # Autentica o usuário
        user = authenticate(request, username=cpf_limpo, password=senha)

        if user is not None:
            # Login bem-sucedido
            login(request, user)
            messages.success(request, f'Bem-vindo(a), {user.first_name}!')

            # Busca a conta associada
            try:
                cliente = user.cliente
                conta = Conta.objects.get(cliente=cliente)
                return redirect('conta', conta_id=conta.id)
            except (Cliente.DoesNotExist, Conta.DoesNotExist):
                messages.error(request, 'Conta não encontrada para este usuário.')
                logout(request)  # desloga para evitar inconsistência
                return render(request, 'banco/acessar_conta.html')
        else:
            messages.error(request, 'CPF ou senha inválidos!')

    return render(request, 'banco/acessar_conta.html')


# =============================================
# SAIR (LOGOUT)
# =============================================
def sair(request):
    logout(request)
    messages.success(request, 'Você saiu da sua conta com sucesso.')
    return redirect('index')