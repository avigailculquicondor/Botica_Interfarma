from datetime import date
from abc import ABC, abstractmethod
import math


# ==========================================================
# CLASES PARA EL CALCULO DEL DESCUENTO 
# ==========================================================

class cEstrategiaDescuento(ABC):

    @abstractmethod
    def CalcularDescuento(self, subtotal):
        pass


class cDescuentoLunes(cEstrategiaDescuento):

    def CalcularDescuento(self, subtotal):
        return round(subtotal * 0.10, 2)


class cSinDescuento(cEstrategiaDescuento):

    def CalcularDescuento(self, subtotal):
        return 0.00


# ==========================================================
# CLASE PRODUCTO
# ==========================================================

class cProducto:

    def __init__(self, e_codigo, e_nombre, e_precio, e_stock, e_stockminimo):
        self.codigo = e_codigo
        self.nombre = e_nombre
        self.precio = e_precio
        self.stock = e_stock
        self.stockminimo = e_stockminimo

    def IngresarStock(self, cantidad):
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")

        self.stock += cantidad

    def DescontarStock(self, cantidad):
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")

        if cantidad > self.stock:
            raise ValueError("No hay stock suficiente para realizar la venta.")

        self.stock -= cantidad

    def ConsultarEstado(self):
        if self.stock <= self.stockminimo:
            return "CRITICO"
        return "NORMAL"

    def __str__(self):
        return (f"{self.codigo} | {self.nombre} | S/ {self.precio:.2f} | "
                f"{self.stock} | {self.stockminimo} | {self.ConsultarEstado()}")


# ==========================================================
# CLASE INVENTARIO
# ==========================================================

class cInventario:

    def __init__(self):
        self.lstProductos = []

    def RegistrarProducto(self, producto):
        # Normalizar el codigo: quitar espacios y comparar sin distinguir
        # mayusculas/minusculas.
        producto.codigo = producto.codigo.strip()

        if producto.codigo == "":
            raise ValueError("El codigo no puede estar vacio.")

        if producto.nombre.strip() == "":
            raise ValueError("El nombre no puede estar vacio.")

        if producto.precio <= 0:
            raise ValueError("El precio debe ser mayor que cero.")

        if producto.stock < 0 or producto.stockminimo < 0:
            raise ValueError("El stock no puede ser negativo.")

        # Validar directamente contra todos los productos registrados.
        codigo_nuevo = producto.codigo.casefold()
        for producto_existente in self.lstProductos:
            codigo_existente = producto_existente.codigo.strip().casefold()
            if codigo_nuevo == codigo_existente:
                raise ValueError(
                    "No se puede registrar: el codigo del producto ya existe."
                )

        self.lstProductos.append(producto)

    def BuscarProducto(self, codigo, mostrar_error=True):
        for producto in self.lstProductos:
            if producto.codigo.lower() == codigo.strip().lower():
                return producto

        if mostrar_error:
            raise LookupError("No se encontro un producto con ese codigo.")

        return None

    def RegistrarIngreso(self, codigo, cantidad):
        producto = self.BuscarProducto(codigo)
        producto.IngresarStock(cantidad)
        return producto

    def ListarInventario(self):
        return self.lstProductos

    def ListarProductosCriticos(self):
        productos_criticos = []

        for producto in self.lstProductos:
            if producto.ConsultarEstado() == "CRITICO":
                productos_criticos.append(producto)

        return productos_criticos


# ==========================================================
# CLASE VENTA
# ==========================================================

class cVenta:

    def __init__(self, e_producto, e_cantidad, e_estrategia, e_fecha):
        self.codigo = e_producto.codigo
        self.nombre = e_producto.nombre
        self.precio = e_producto.precio
        self.cantidad = e_cantidad
        self.fecha = e_fecha

        # Los precios registrados ya incluyen IGV.
        # Se calcula el descuento sobre el importe final y NO se vuelve a sumar IGV.
        self.subtotal = round(self.precio * self.cantidad, 2)
        self.descuento = e_estrategia.CalcularDescuento(self.subtotal)
        self.total = round(self.subtotal - self.descuento, 2)

        # Desglose informativo del IGV incluido en el total (no se agrega nuevamente).
        self.baseimponible = round(self.total / 1.18, 2)
        self.igv = round(self.total - self.baseimponible, 2)


# ==========================================================
# CLASE BOTICA: COORDINA EL INVENTARIO Y LAS VENTAS
# ==========================================================

class cBotica:

    def __init__(self):
        self.objInventario = cInventario()
        self.lstVentas = []

    def RegistrarProducto(self, producto):
        self.objInventario.RegistrarProducto(producto)

    def RegistrarIngreso(self, codigo, cantidad):
        return self.objInventario.RegistrarIngreso(codigo, cantidad)

    def BuscarProducto(self, codigo):
        return self.objInventario.BuscarProducto(codigo)

    def ListarInventario(self):
        return self.objInventario.ListarInventario()

    def ConsultarProductosCriticos(self):
        return self.objInventario.ListarProductosCriticos()

    def RegistrarVenta(self, codigo, cantidad, dia_semana=None):
        producto = self.objInventario.BuscarProducto(codigo)

        if cantidad <= 0:
            raise ValueError("La cantidad debe ser un entero mayor que cero.")

        if cantidad > producto.stock:
            raise ValueError("La cantidad solicitada supera el stock disponible.")

        # date.weekday(): lunes = 0, martes = 1, ..., domingo = 6
        if dia_semana == None:
            dia_semana = date.today().weekday()

        # Aplicar 10% únicamente cuando el subtotal de la compra
        # sea mayor a S/ 200, sin considerar el día de la semana.
        subtotal_compra = round(producto.precio * cantidad, 2)

        if subtotal_compra > 200:
            estrategia = cDescuentoLunes()
        else:
            estrategia = cSinDescuento()

        fecha_venta = date.today().strftime("%d/%m/%Y")
        objVenta = cVenta(producto, cantidad, estrategia, fecha_venta)

        # El stock se descuenta solamente cuando la venta ya fue validada.
        producto.DescontarStock(cantidad)
        self.lstVentas.append(objVenta)

        return objVenta

    def ListarVentas(self):
        return self.lstVentas

    def CalcularTotalRecaudado(self):
        total_recaudado = 0

        for venta in self.lstVentas:
            total_recaudado += venta.total

        return round(total_recaudado, 2)


# ==========================================================
# FUNCIONES DE APOYO PARA EL MENU
# ==========================================================

def LeerEntero(mensaje):
    while True:
        try:
            numero = int(input(mensaje))
            return numero
        except ValueError:
            print("Error: debe ingresar un numero entero.")


def LeerDecimal(mensaje):
    while True:
        try:
            numero = float(input(mensaje))

            if not math.isfinite(numero) or numero <= 0:
                print("Error: ingrese un numero valido mayor que cero.")
                continue

            return numero

        except ValueError:
            print("Error: solo se permiten numeros, no letras.")


def MostrarComprobante(venta):
    print("\n==============================================")
    print("          BOTICAS INTERFARMA")
    print("             COMPROBANTE")
    print("==============================================")
    print("Fecha:", venta.fecha)
    print("----------------------------------------------")
    print("Codigo:", venta.codigo)
    print("Producto:", venta.nombre)
    print("Precio unitario: S/", f"{venta.precio:.2f}")
    print("Cantidad:", venta.cantidad)
    print("----------------------------------------------")
    print("Subtotal:          S/", f"{venta.subtotal:.2f}")
    print("Descuento:         S/", f"{venta.descuento:.2f}")
    print("Precio Sin IGV:    S/", f"{venta.baseimponible:.2f}")
    print("IGV incluido (18%): S/", f"{venta.igv:.2f}")
    print("----------------------------------------------")
    print("TOTAL A PAGAR:     S/", f"{venta.total:.2f}")
    print("==============================================")
    print("Gracias por su compra.")


def RegistrarProductoMenu(objBotica):
    print("\n--- REGISTRO DE PRODUCTO ---")
    codigo = input("Ingrese codigo: ").strip()

    # Comprobar el codigo inmediatamente, antes de solicitar los demas datos.
    if objBotica.objInventario.BuscarProducto(codigo, False) is not None:
        raise ValueError(
            "No se puede registrar: el codigo del producto ya existe."
        )

    nombre = input("Ingrese nombre: ").strip()
    precio = LeerDecimal("Ingrese precio unitario: S/ ")
    stock = LeerEntero("Ingrese stock inicial: ")
    stockminimo = LeerEntero("Ingrese stock minimo: ")

    producto = cProducto(codigo, nombre, precio, stock, stockminimo)
    objBotica.RegistrarProducto(producto)
    print("Producto registrado correctamente.")


def RegistrarIngresoMenu(objBotica):
    print("\n--- INGRESO DE MERCADERIA ---")
    codigo = input("Ingrese codigo del producto: ").strip()
    cantidad = LeerEntero("Ingrese cantidad recibida: ")

    producto = objBotica.RegistrarIngreso(codigo, cantidad)
    print("Ingreso registrado correctamente.")
    print("Stock actualizado:", producto.stock)
    print("Estado:", producto.ConsultarEstado())


def MostrarInventario(objBotica):
    print("\n--- INVENTARIO GENERAL ---")
    productos = objBotica.ListarInventario()

    if len(productos) == 0:
        print("No hay productos registrados.")
        return

    print("CODIGO | PRODUCTO | PRECIO | STOCK | MINIMO | ESTADO")
    for producto in productos:
        print(producto)


def BuscarProductoMenu(objBotica):
    print("\n--- BUSCAR PRODUCTO ---")
    codigo = input("Ingrese codigo: ").strip()
    producto = objBotica.BuscarProducto(codigo)
    print("Producto encontrado:")
    print("Codigo:", producto.codigo)
    print("Nombre:", producto.nombre)
    print("Precio: S/", f"{producto.precio:.2f}")
    print("Stock actual:", producto.stock)
    print("Stock minimo:", producto.stockminimo)
    print("Estado:", producto.ConsultarEstado())


def RegistrarVentaMenu(objBotica):
    print("\n--- REGISTRO DE VENTA ---")
    codigo = input("Ingrese codigo del medicamento: ").strip()
    cantidad = LeerEntero("Ingrese cantidad solicitada: ")

    venta = objBotica.RegistrarVenta(codigo, cantidad)
    MostrarComprobante(venta)

    producto = objBotica.BuscarProducto(codigo)
    print("Stock restante:", producto.stock)

    if producto.ConsultarEstado() == "CRITICO":
        print("ALERTA: El producto se encuentra en estado CRITICO.")
        print("Se recomienda solicitar reposicion.")


def MostrarProductosCriticos(objBotica):
    print("\n--- PRODUCTOS QUE REQUIEREN REPOSICION ---")
    productos = objBotica.ConsultarProductosCriticos()

    if len(productos) == 0:
        print("No hay productos con stock critico.")
        return

    print("CODIGO | PRODUCTO | STOCK ACTUAL | STOCK MINIMO")
    for producto in productos:
        print(f"{producto.codigo} | {producto.nombre} | "
              f"{producto.stock} | {producto.stockminimo}")


def MostrarVentas(objBotica):
    print("--- LISTADO DETALLADO DE VENTAS ---")
    ventas = objBotica.ListarVentas()

    if len(ventas) == 0:
        print("Todavia no se han registrado ventas.")
        return

    print("REGLA DE DESCUENTO: 10% para compras superiores a S/ 200.00")
    print("El descuento no depende del dia de la semana.")

    for numero, venta in enumerate(ventas, start=1):
        print("----------------------------------------------")
        print(f"VENTA N. {numero}")
        print("----------------------------------------------")
        print("Fecha:", venta.fecha)
        print("Codigo:", venta.codigo)
        print("Producto:", venta.nombre)
        print("Cantidad:", venta.cantidad)
        print(f"Subtotal:          S/ {venta.subtotal:.2f}")

        if venta.descuento > 0:
            print("Condicion: Compra superior a S/ 200.00")
            print("Descuento aplicado: 10%")
        else:
            print("Condicion: Compra de S/ 200.00 o menos")
            print("Descuento aplicado: 0%")

        print(f"Descuento:         S/ {venta.descuento:.2f}")
        print(f"Precio sin IGV:    S/ {venta.baseimponible:.2f}")
        print(f"IGV incluido (18%): S/ {venta.igv:.2f}")
        print("----------------------------------------------")
        print(f"TOTAL A PAGAR:     S/ {venta.total:.2f}")
        print("----------------------------------------------")


def MostrarResumenVentas(objBotica):
    print("\n--- RESUMEN DE VENTAS ---")
    ventas = objBotica.ListarVentas()

    print("Cantidad de ventas registradas:", len(ventas))
    print("Total recaudado: S/", f"{objBotica.CalcularTotalRecaudado():.2f}")


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    objBotica = cBotica()

    while True:
        print("\n==================================================")
        print("       SISTEMA DE INVENTARIO - BOTICAS INTERFARMA")
        print("==================================================")
        print("1. Registrar producto")
        print("2. Registrar ingreso de mercaderia")
        print("3. Listar inventario")
        print("4. Buscar producto por codigo")
        print("5. Registrar venta")
        print("6. Consultar productos con stock critico")
        print("7. Listar ventas realizadas")
        print("8. Mostrar resumen de ventas")
        print("9. Salir")

        opcion = input("Seleccione una opcion: ").strip()

        try:
            if opcion == "1":
                RegistrarProductoMenu(objBotica)

            elif opcion == "2":
                RegistrarIngresoMenu(objBotica)

            elif opcion == "3":
                MostrarInventario(objBotica)

            elif opcion == "4":
                BuscarProductoMenu(objBotica)

            elif opcion == "5":
                RegistrarVentaMenu(objBotica)

            elif opcion == "6":
                MostrarProductosCriticos(objBotica)

            elif opcion == "7":
                MostrarVentas(objBotica)

            elif opcion == "8":
                MostrarResumenVentas(objBotica)

            elif opcion == "9":
                print("Gracias por utilizar el sistema.")
                break

            else:
                print("Opcion incorrecta. Seleccione una opcion del 1 al 9.")

        except (ValueError, LookupError) as error:
            print("No se pudo completar la operacion:", error)


if __name__ == "__main__":
    main()
