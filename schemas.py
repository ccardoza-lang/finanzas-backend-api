from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date, datetime

# --- 1. ESQUEMAS DE SEGURIDAD (Login) ---
class UserCreate(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

# --- 2. ESQUEMAS DE CLIENTE (Datos Socioeconómicos) ---
class ClienteBase(BaseModel):
    dni: str = Field(..., min_length=8, max_length=8)
    nombres: str
    apellidos: str
    email: str
    telefono: str
    ingreso_mensual: float
    edad: int
    calificacion_sentinel: str = "Normal" # Normal, CPP, Deficiente, etc.
    direccion_actual: str

class ClienteCreate(ClienteBase):
    pass

class ClienteResponse(ClienteBase):
    id: int
    class Config:
        from_attributes = True

# --- 3. ESQUEMAS DE INMUEBLE (Oferta Inmobiliaria) ---
class InmuebleBase(BaseModel):
    codigo_proyecto: str
    direccion: str
    tipo: str # Departamento, Casa
    area_m2: float
    precio_venta: float
    moneda_venta: str # PEN o USD

class InmuebleCreate(InmuebleBase):
    pass

class InmuebleResponse(InmuebleBase):
    id: int
    estado: str
    class Config:
        from_attributes = True

# --- 4. ESQUEMAS DE COTIZACIÓN (El Motor Financiero) ---

class CotizacionInput(BaseModel):
    # Relaciones
    cliente_id: int
    inmueble_id: int
    
    # Datos del Crédito
    moneda_prestamo: str = "PEN" # El sistema debe funcionar para Soles o Dólares
    precio_final_inmueble: float # Puede ser menor al precio de lista si hubo dscto
    
    # Financiamiento
    porcentaje_cuota_inicial: float # Ej: 10.0 para 10%
    # El Bono del Buen Pagador (BBP) es un subsidio del estado clave en MiVivienda
    monto_bono_buen_pagador: float = 0.0 
    
    # Tasas y Plazos
    tipo_tasa: str # "Nominal" o "Efectiva"
    valor_tasa: float # Porcentaje (ej: 9.5)
    capitalizacion: int = 30 # Solo si es nominal (días)
    plazo_anios: int # Ej: 20 años
    
    # Periodo de Gracia (Requisito explícito del enunciado)
    tipo_periodo_gracia: str = "Sin Gracia" # "Sin Gracia", "Parcial", "Total"
    meses_gracia: int = 0
    
    # Costos Adicionales (Norma de Transparencia)
    seguro_desgravamen_porc: float # % mensual sobre saldo
    seguro_riesgo_porc: float # % anual sobre valor inmueble
    gastos_administrativos: float = 0.0 # Monto fijo mensual

    class Config:
        from_attributes = True

class CotizacionResponse(BaseModel):
    id: int
    fecha_cotizacion: datetime
    # Resultados calculados
    monto_prestamo: float
    cuota_mensual_referencial: float
    tcea: float
    van: float
    tir: float
    cronograma_json: str # Se envía como texto JSON para que el frontend lo parsee
    
    class Config:
        from_attributes = True