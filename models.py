from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
import datetime

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True)
    password = Column(String) 
    transacciones = relationship("Transaccion", back_populates="dueno")

class Transaccion(Base):
    __tablename__ = "transacciones"
    id = Column(Integer, primary_key=True, index=True)
    monto = Column(Float)
    moneda = Column(String)
    lugar = Column(String)
    descripcion = Column(String)
    categoria = Column(String)
    fecha = Column(DateTime, default=datetime.datetime.utcnow)
    
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    dueno = relationship("Usuario", back_populates="transacciones")