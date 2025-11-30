from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from database import engine, Base, get_db
import models, schemas, crud, logic, auth_utils
import json
from fastapi.middleware.cors import CORSMiddleware # <--- Importar esto

# 1. Crear tablas en la BD (Si no existen)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="API Inmobiliaria - Crédito MiVivienda")

# --- AGREGAR ESTO PARA QUE ANGULAR PUEDA CONECTARSE ---
origins = [
    "http://localhost:4200", # El puerto donde corre Angular
    "http://127.0.0.1:4200",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"], # Permitir todos los métodos (GET, POST, PUT, DELETE)
    allow_headers=["*"], # Permitir todos los headers (Authorization, Content-Type)
)
# -------------------------------------------------------

# Configuración para que el candadito de Swagger funcione
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# --- DEPENDENCIA DE SEGURIDAD (El Guardián) ---
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    user = auth_utils.decode_access_token(token, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas o sesión expirada",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

# ==========================================
# 1. RUTAS DE AUTENTICACIÓN (Login/Registro)
# ==========================================

@app.post("/api/registrar-usuario", tags=["Seguridad"])
def registrar_usuario(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="El usuario ya existe")
    return crud.create_user(db=db, user=user)

@app.post("/token", response_model=schemas.Token, tags=["Seguridad"])
def login_para_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # 1. Buscar usuario
    user = crud.get_user_by_username(db, form_data.username)
    # 2. Verificar contraseña
    if not user or not auth_utils.verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # 3. Generar Token
    access_token = auth_utils.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

# ==========================================
# 2. GESTIÓN DE CLIENTES (Protegido)
# ==========================================

@app.post("/api/clientes", response_model=schemas.ClienteResponse, tags=["Gestión"])
def crear_cliente(cliente: schemas.ClienteCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(get_current_user)):
    return crud.create_cliente(db=db, cliente=cliente)

@app.get("/api/clientes", response_model=list[schemas.ClienteResponse], tags=["Gestión"])
def listar_clientes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(get_current_user)):
    return crud.get_clientes(db, skip=skip, limit=limit)

# ==========================================
# 3. GESTIÓN DE INMUEBLES (Protegido)
# ==========================================

@app.post("/api/inmuebles", response_model=schemas.InmuebleResponse, tags=["Gestión"])
def crear_inmueble(inmueble: schemas.InmuebleCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(get_current_user)):
    return crud.create_inmueble(db=db, inmueble=inmueble)

@app.get("/api/inmuebles", response_model=list[schemas.InmuebleResponse], tags=["Gestión"])
def listar_inmuebles(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(get_current_user)):
    return crud.get_inmuebles(db, skip=skip, limit=limit)

# ==========================================
# 4. MOTOR DE COTIZACIÓN (El Núcleo)
# ==========================================

@app.post("/api/cotizar", response_model=schemas.CotizacionResponse, tags=["Cotización"])
def generar_cotizacion(
    datos: schemas.CotizacionInput, 
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(get_current_user)
):
    # 1. Validar que cliente e inmueble existan
    cliente = db.query(models.Cliente).filter(models.Cliente.id == datos.cliente_id).first()
    inmueble = db.query(models.Inmueble).filter(models.Inmueble.id == datos.inmueble_id).first()
    
    if not cliente or not inmueble:
        raise HTTPException(status_code=404, detail="Cliente o Inmueble no encontrados")

    # 2. Ejecutar Lógica Financiera (logic.py)
    resultado_calculo = logic.calcular_cotizacion(datos)
    
    # 3. Preparar datos para guardar
    cronograma_str = json.dumps(resultado_calculo["cronograma"])
    
    # 4. Crear objeto Cotizacion (Mezcla de Inputs y Outputs)
    nueva_cotizacion = models.Cotizacion(
        # Relaciones
        vendedor_id=current_user.id,
        cliente_id=datos.cliente_id,
        inmueble_id=datos.inmueble_id,
        
        # Inputs guardados
        moneda_prestamo=datos.moneda_prestamo,
        precio_final_inmueble=datos.precio_final_inmueble,
        porcentaje_cuota_inicial=datos.porcentaje_cuota_inicial,
        monto_cuota_inicial=datos.precio_final_inmueble * (datos.porcentaje_cuota_inicial / 100),
        monto_bono_buen_pagador=datos.monto_bono_buen_pagador,
        monto_prestamo=resultado_calculo["monto_prestamo"],
        
        tipo_tasa=datos.tipo_tasa,
        valor_tasa=datos.valor_tasa,
        capitalizacion=datos.capitalizacion,
        plazo_meses=datos.plazo_anios * 12,
        
        tipo_periodo_gracia=datos.tipo_periodo_gracia,
        meses_gracia=datos.meses_gracia,
        
        seguro_desgravamen_porc=datos.seguro_desgravamen_porc,
        seguro_riesgo_porc=datos.seguro_riesgo_porc,
        gastos_administrativos=datos.gastos_administrativos,
        
        # Outputs Calculados
        tcea=resultado_calculo["tcea"],
        van=resultado_calculo["van"],
        tir=resultado_calculo["tir"],
        cuota_mensual_referencial=resultado_calculo["cuota_mensual_referencial"],
        cronograma_json=cronograma_str
    )
    
    # En main.py, bajo la sección de Clientes
@app.put("/api/clientes/{cliente_id}", response_model=schemas.ClienteResponse, tags=["Gestión"])
def actualizar_cliente(cliente_id: int, cliente: schemas.ClienteCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(get_current_user)):
    return crud.update_cliente(db, cliente_id, cliente)

    # 5. Guardar en BD
    db.add(nueva_cotizacion)
    db.commit()
    db.refresh(nueva_cotizacion)
    
    return nueva_cotizacion