"""Propiedades que deben cumplir todas las opciones en todos los estados alcanzables."""

# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB fractions.Fraction: se usa para comprobar que las probabilidades son exactas.
from fractions import Fraction

# Constantes del contrato: utilidades, jugadores y número máximo de turnos.
from src.juego.contrato import EMPATE, GANA_PERSONA, GANA_PNJ, PERSONA, PNJ, TURNOS_MAXIMOS
# Juego de la Opción 1.
from src.juego.opcion1_cripta import Cripta
# Juego de la Opción 3.
from src.juego.opcion3_guarida import Guarida


# Recorre el juego y devuelve TODOS los estados que se pueden alcanzar desde el inicial.
def estados_alcanzables(juego):
    # Estado inicial.
    inicio = juego.estado_inicial()
    # Conjunto de estados ya vistos.
    vistos = {inicio}
    # Lista de estados por explorar.
    pendientes = [inicio]
    # Mientras queden estados por explorar...
    while pendientes:
        # Saca uno.
        estado = pendientes.pop()
        # Recorre sus acciones legales.
        for accion in juego.acciones_legales(estado):
            # Recorre cada rama del dado de esa acción.
            for rama in juego.ramas(estado, accion):
                # Si el estado es nuevo...
                if rama.estado not in vistos:
                    # ...lo marca como visto.
                    vistos.add(rama.estado)
                    # ...y lo agrega para explorarlo después.
                    pendientes.append(rama.estado)
    # Devuelve todos los estados encontrados.
    return vistos


# Pruebas comunes a las dos opciones (no es TestCase por sí sola: se combina con unittest.TestCase abajo).
class PropiedadesComunes:
    # Juego a probar (cada subclase lo define).
    juego = None
    # Utilidades posibles en un estado terminal.
    utilidades_posibles = {GANA_PNJ, EMPATE, GANA_PERSONA}

    # LIB classmethod setUpClass: se ejecuta una sola vez antes de las pruebas de la clase.
    @classmethod
    def setUpClass(cls):
        # Calcula todos los estados alcanzables una sola vez.
        cls.estados = estados_alcanzables(cls.juego)

    # Debe haber más de un estado alcanzable.
    def test_hay_estados_alcanzables(self):
        # LIB assertGreater: falla si el primer valor no es mayor que el segundo.
        self.assertGreater(len(self.estados), 1)

    # Las ramas deben ser exactas, agrupadas y sumar 1.
    def test_ramas_exactas_agrupadas_y_que_suman_uno(self):
        # Recorre cada estado alcanzable.
        for estado in self.estados:
            # Recorre cada acción legal.
            for accion in self.juego.acciones_legales(estado):
                # Ramas de esa acción.
                ramas = self.juego.ramas(estado, accion)
                # La suma de probabilidades debe ser exactamente 1.
                self.assertEqual(sum(r.probabilidad for r in ramas), 1)
                # Todas deben ser Fraction.
                self.assertTrue(all(type(r.probabilidad) is Fraction for r in ramas))
                # No debe haber dos ramas con el mismo estado (están agrupadas).
                self.assertEqual(len({r.estado for r in ramas}), len(ramas))

    # Estados no terminales tienen acciones sin repetir; los terminales, ninguna.
    def test_estados_no_terminales_tienen_acciones_sin_repetir(self):
        # Recorre cada estado.
        for estado in self.estados:
            # Acciones legales del estado.
            acciones = self.juego.acciones_legales(estado)
            # Si es terminal...
            if self.juego.es_terminal(estado):
                # ...no debe tener acciones.
                self.assertEqual(acciones, [])
            # Si no es terminal...
            else:
                # ...debe tener al menos una acción.
                self.assertTrue(acciones)
                # ...y no debe haber acciones repetidas.
                self.assertEqual(len(set(acciones)), len(acciones))

    # Los turnos avanzan de uno en uno y los jugadores se alternan.
    def test_turnos_avanzan_de_uno_en_uno_y_alternan(self):
        # Recorre cada estado.
        for estado in self.estados:
            # Salta los terminales.
            if self.juego.es_terminal(estado):
                # Pasa al siguiente.
                continue
            # Jugador esperado: persona en turnos impares, PNJ en pares.
            esperado = PERSONA if estado.turno % 2 == 1 else PNJ
            # Debe coincidir con el jugador del juego.
            self.assertEqual(self.juego.jugador_actual(estado), esperado)
            # Recorre cada acción y cada rama.
            for accion in self.juego.acciones_legales(estado):
                # Cada rama...
                for rama in self.juego.ramas(estado, accion):
                    # ...debe estar exactamente un turno después.
                    self.assertEqual(rama.estado.turno, estado.turno + 1)

    # Nunca se pasa de 6 turnos.
    def test_nunca_se_pasa_de_seis_turnos(self):
        # Recorre cada estado.
        for estado in self.estados:
            # LIB assertLessEqual: falla si el primer valor es mayor que el segundo. El turno máximo es 7.
            self.assertLessEqual(estado.turno, TURNOS_MAXIMOS + 1)
            # Si el turno pasó de 6...
            if estado.turno > TURNOS_MAXIMOS:
                # ...el estado debe ser terminal.
                self.assertTrue(self.juego.es_terminal(estado))

    # La utilidad de los estados terminales debe ser un valor válido.
    def test_utilidad_valida_en_estados_terminales(self):
        # Recorre cada estado.
        for estado in self.estados:
            # Solo los terminales.
            if self.juego.es_terminal(estado):
                # LIB assertIn: falla si el valor no está en el conjunto.
                self.assertIn(self.juego.utilidad(estado), self.utilidades_posibles)


# Pruebas de la cripta: combina las comunes con unittest.TestCase.
class PropiedadesCripta(PropiedadesComunes, unittest.TestCase):
    # Juego a probar.
    juego = Cripta()

    # Los PV nunca salen de sus límites.
    def test_pv_dentro_de_los_limites(self):
        # Recorre cada estado.
        for estado in self.estados:
            # [C1] MODIFICABLE: al cambiar los PV máximos del paladín, se cambia el 12.
            self.assertTrue(0 <= estado.pv_paladin <= 12)
            # [C2] MODIFICABLE: al cambiar los PV máximos del nigromante, se cambia el 11.
            self.assertTrue(0 <= estado.pv_nigromante <= 11)


# Pruebas de la guarida: combina las comunes con unittest.TestCase.
class PropiedadesGuarida(PropiedadesComunes, unittest.TestCase):
    # Juego a probar.
    juego = Guarida()
    # En la guarida no existe el empate.
    utilidades_posibles = {GANA_PNJ, GANA_PERSONA}

    # El ruido nunca pasa de 3.
    def test_ruido_no_pasa_de_tres(self):
        # Recorre cada estado.
        for estado in self.estados:
            # [C3] MODIFICABLE: al cambiar el ruido del dragón, se cambia el 3.
            self.assertLessEqual(estado.ruido, 3)

    # El tesoro nunca supera el total del mapa.
    def test_tesoro_nunca_supera_el_total(self):
        # Recorre cada estado.
        for estado in self.estados:
            # [C4] MODIFICABLE: al cambiar los tesoros del mapa, se cambia el 5 (suma total).
            self.assertLessEqual(estado.puntos_tesoro, 5)


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
