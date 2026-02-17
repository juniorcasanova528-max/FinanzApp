from fastapi import FastAPI, Depends, Request, Form, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import models
from database import engine, SessionLocal
import re  # Para validar que el nombre no tenga símbolos

models.Base.metadata.create_all(bind=engine)
app = FastAPI()
templates = Jinja2Templates(directory="templates")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

# --- 1. RUTA PRINCIPAL (DASHBOARD) ---
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    user_id = request.cookies.get("usuario_id")
    if not user_id: return RedirectResponse(url="/login")

    usuario = db.query(models.Usuario).filter(models.Usuario.id == int(user_id)).first()
    if not usuario: return RedirectResponse(url="/login")

    transacciones = db.query(models.Transaccion).filter(models.Transaccion.usuario_id == int(user_id)).order_by(models.Transaccion.id.desc()).all()
    t_usd = sum(t.monto for t in transacciones if t.moneda == "USD") or 0.0
    t_ves = sum(t.monto for t in transacciones if t.moneda == "VES") or 0.0
    
    return templates.TemplateResponse("index.html", {
        "request": request, "transacciones": transacciones, 
        "total_usd": t_usd, "total_ves": t_ves, "usuario": usuario
    })

# --- 2. RUTAS DE ACCESO (LOGIN Y REGISTRO) ---
@app.get("/login", response_class=HTMLResponse)
async def vista_login(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "modo_registro": False})

@app.get("/registro", response_class=HTMLResponse)
async def vista_registro(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "modo_registro": True})

@app.post("/login")
async def login(request: Request, response: Response, nombre: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    # Buscamos al usuario por nombre
    user = db.query(models.Usuario).filter(models.Usuario.nombre == nombre).first()
    
    # VALIDACIÓN: Usuario no existe o contraseña no coincide
    if not user or user.password != password:
        return templates.TemplateResponse("login.html", {
            "request": request, 
            "modo_registro": False, 
            "error": "Usuario o contraseña incorrectos"
        })
    
    # Si los datos son correctos
    res = RedirectResponse(url="/", status_code=303)
    res.set_cookie(key="usuario_id", value=str(user.id))
    return res

@app.post("/registrar_usuario")
async def crear_usuario(request: Request, nombre: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    if not re.match("^[a-zA-Z0-9 ]*$", nombre):
        return templates.TemplateResponse("login.html", {
            "request": request, "modo_registro": True, "error": "El nombre no puede tener símbolos especiales"
        })

    if len(password) < 8:
        return templates.TemplateResponse("login.html", {
            "request": request, "modo_registro": True, "error": "La contraseña debe tener al menos 8 caracteres"
        })

    usuario_check = db.query(models.Usuario).filter(models.Usuario.nombre == nombre).first()
    if usuario_check:
        return templates.TemplateResponse("login.html", {
            "request": request, "modo_registro": True, "error": "El nombre de usuario ya está registrado"
        })

    nuevo = models.Usuario(nombre=nombre, password=password)
    db.add(nuevo)
    db.commit()
    return RedirectResponse(url="/login", status_code=303)

@app.get("/logout")
async def logout():
    res = RedirectResponse(url="/login")
    res.delete_cookie("usuario_id")
    return res

# --- 3. RUTAS DE TRANSACCIONES ---
@app.post("/registrar_ui")
async def registrar_gasto(request: Request, monto: str = Form(...), lugar: str = Form(...), descripcion: str = Form(...), moneda: str = Form(...), db: Session = Depends(get_db)):
    user_id = request.cookies.get("usuario_id")
    if not user_id: return RedirectResponse(url="/login")

    cat = "Otros"
    d = descripcion.lower()
    if any(x in d for x in ["comida", "hambre", "almuerzo", "cena"]): cat = "Alimentos"
    elif any(x in d for x in ["taxi", "bus", "gasolina"]): cat = "Transporte"
    elif any(x in d for x in ["farmacia", "medicina"]): cat = "Salud"

    nueva_t = models.Transaccion(
        monto=float(monto.replace(",", ".")), 
        lugar=lugar, 
        descripcion=descripcion, 
        moneda=moneda, 
        categoria=cat, 
        usuario_id=int(user_id)
    )
    db.add(nueva_t)
    db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.post("/borrar/{t_id}")
async def borrar(t_id: int, db: Session = Depends(get_db)):
    t = db.query(models.Transaccion).filter(models.Transaccion.id == t_id).first()
    if t:
        db.delete(t)
        db.commit()
    return RedirectResponse(url="/", status_code=303)