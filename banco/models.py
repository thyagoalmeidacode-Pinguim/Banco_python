from django.db import models
from django.contrib.auth.models import User #Importr para criar usuários

class Cliente(models.Model): 
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True) #adciocnar null=True, blank=True
    nome = models.CharField(max_length=100)

    def __str__(self):
        return self.nome

class Conta(models.Model):
    numero = models.CharField(max_length=10, unique=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    saldo = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    def __str__(self):
        return f"Conta {self.numero} - {self.cliente.nome}"
    
    def depositar(self, valor):
        self.saldo += valor
        self.save()
    
    def sacar(self, valor):
        if valor <= self.saldo:
            self.saldo -= valor
            self.save()
            return True
        return False

class Movimento(models.Model):
    TIPO_CHOICES = [
        ('deposito', 'Depósito'),
        ('saque', 'Saque'),
    ]
    
    conta = models.ForeignKey(Conta, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.tipo} - R$ {self.valor}"