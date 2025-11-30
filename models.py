from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, Text, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

# --- 1. SEGURIDAD (Login) ---
class Rol(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    nombre_rol = Column(String(50), unique=True, nullable=False)
    usuarios = relationship("Usuario", back_populates="rol")

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    rol_id = Column(Integer, ForeignKey("roles.id"))
    rol = relationship("Rol", back_populates="usuarios")
    
    # Relación con las cotizaciones que haga el vendedor
    cotizaciones = relationship("Cotizacion", back_populates="vendedor")

# --- 2. GESTIÓN INMOBILIARIA (Requisitos del Enunciado) ---

class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True, index=True)
    dni = Column(String(8), unique=True, index=True)
    nombres = Column(String(100))
    apellidos = Column(String(100))
    email = Column(String(100))
    telefono = Column(String(20))
    
    # Datos Socioeconómicos (Requisito explícito)
    ingreso_mensual = Column(Float)
    edad = Column(Integer)
    calificacion_sentinel = Column(String(20)) # Ej: Normal, CPP, etc.
    direccion_actual = Column(String(200))
    
    cotizaciones = relationship("Cotizacion", back_populates="cliente")

class Inmueble(Base):
    __tablename__ = "inmuebles"
    id = Column(Integer, primary_key=True, index=True)
    codigo_proyecto = Column(String(50)) # Ej: "RES-MIR-01"
    direccion = Column(String(200))
    tipo = Column(String(50)) # Departamento, Casa, Loft
    area_m2 = Column(Float)
    precio_venta = Column(Float) # Precio de lista
    moneda_venta = Column(String(3)) # PEN o USD
    estado = Column(String(20), default="Disponible") # Disponible, Vendido, Separado
    
    cotizaciones = relationship("Cotizacion", back_populates="inmueble")

# --- 3. MOTOR FINANCIERO (Crédito MiVivienda) ---

class Cotizacion(Base):
    __tablename__ = "cotizaciones"
    id = Column(Integer, primary_key=True, index=True)
    fecha_cotizacion = Column(DateTime, default=datetime.utcnow)
    
    # Relaciones
    vendedor_id = Column(Integer, ForeignKey("usuarios.id"))
    cliente_id = Column(Integer, ForeignKey("clientes.id"))
    inmueble_id = Column(Integer, ForeignKey("inmuebles.id"))
    
    # Configuración del Crédito (Inputs)
    moneda_prestamo = Column(String(3)) # PEN o USD
    precio_final_inmueble = Column(Float) # Puede tener descuento sobre precio lista
    porcentaje_cuota_inicial = Column(Float)
    monto_cuota_inicial = Column(Float)
    monto_bono_buen_pagador = Column(Float) # Subsidio del estado (BBP)
    monto_prestamo = Column(Float) # Precio - Inicial - Bono
    
    # Tasas y Plazos
    tipo_tasa = Column(String(20)) # Nominal o Efectiva
    valor_tasa = Column(Float)
    capitalizacion = Column(Integer, default=30) # Solo si es Nominal
    plazo_meses = Column(Integer) # Tiempo total (ej. 240 meses)
    
    # Periodo de Gracia
    tipo_periodo_gracia = Column(String(20)) # "Sin Gracia", "Parcial", "Total"
    meses_gracia = Column(Integer, default=0)
    
    # Costos Adicionales (Seguros y Gastos)
    seguro_desgravamen_porc = Column(Float)
    seguro_riesgo_porc = Column(Float)
    gastos_administrativos = Column(Float)
    
    # Resultados Financieros (Outputs Calculados)
    tcea = Column(Float)
    van = Column(Float) # Valor Actual Neto del flujo
    tir = Column(Float) # Tasa Interna de Retorno
    cuota_mensual_referencial = Column(Float) # Cuota promedio o primera cuota
    
    # El Cronograma se guarda como texto JSON para no crear 240 filas en otra tabla
    cronograma_json = Column(Text) 
    
    vendedor = relationship("Usuario", back_populates="cotizaciones")
    cliente = relationship("Cliente", back_populates="cotizaciones")
    inmueble = relationship("Inmueble", back_populates="cotizaciones")