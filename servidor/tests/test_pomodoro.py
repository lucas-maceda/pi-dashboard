from dashboard.pomodoro import Pomodoro

DUR = {"foco": 25, "descanso": 5, "largo": 15, "cada": 2}


class Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_empieza_en_foco_parado():
    p = Pomodoro(DUR, reloj=Reloj())
    e = p.estado()
    assert (e["fase"], e["corriendo"], e["restante"], e["fin"], e["ciclos"]) == ("foco", False, 1500, None, 0)


def test_iniciar_pausar_y_seguir():
    r = Reloj()
    p = Pomodoro(DUR, reloj=r)
    p.iniciar()
    assert p.estado()["fin"] == 2500
    r.t += 100
    assert p.estado()["restante"] == 1400
    p.pausar()
    r.t += 500
    assert p.estado()["restante"] == 1400
    p.iniciar()
    assert p.estado()["fin"] == r.t + 1400


def test_tick_cambia_de_fase_y_se_para():
    r = Reloj()
    p = Pomodoro(DUR, reloj=r)
    p.iniciar()
    r.t += 1499
    assert p.tick() is False
    r.t += 1
    assert p.tick() is True
    e = p.estado()
    assert (e["fase"], e["corriendo"], e["restante"], e["ciclos"]) == ("descanso", False, 300, 1)


def test_descanso_largo_cada_n_focos_y_saltar():
    p = Pomodoro(DUR, reloj=Reloj())
    p.saltar()  # foco 1 -> descanso
    p.saltar()  # -> foco
    p.saltar()  # foco 2 -> largo
    assert (p.fase, p.ciclos) == ("largo", 2)
    p.saltar()
    assert p.fase == "foco"


def test_reiniciar_y_cambiar_duraciones():
    p = Pomodoro(DUR, reloj=Reloj())
    p.saltar()
    p.reiniciar()
    assert (p.fase, p.ciclos, p.estado()["restante"]) == ("foco", 0, 1500)
    p.cambiar_duraciones({**DUR, "foco": 50})
    assert p.estado()["restante"] == 3000


def test_por_defecto_usa_un_reloj_monotono():
    import time
    p = Pomodoro(DUR)
    assert abs(p.estado()["ahora"] - time.monotonic()) < 1


def test_cambiar_duraciones_conserva_el_avance_en_pausa():
    r = Reloj()
    p = Pomodoro(DUR, reloj=r)
    p.iniciar()
    r.t += 100
    p.pausar()
    p.cambiar_duraciones({**DUR, "foco": 50})
    assert p.estado()["restante"] == 1400


def test_cambiar_duraciones_corriendo_no_toca_el_fin():
    r = Reloj()
    p = Pomodoro(DUR, reloj=r)
    p.iniciar()
    p.cambiar_duraciones({**DUR, "foco": 50})
    assert p.estado()["fin"] == 2500
    p.pausar()
    assert p.estado()["restante"] == 1500


def test_cambiar_duraciones_otra_fase_sin_empezar():
    p = Pomodoro(DUR, reloj=Reloj())
    p.saltar()  # descanso de 5 min sin empezar
    p.cambiar_duraciones({**DUR, "descanso": 10})
    assert p.estado()["restante"] == 600
    p.cambiar_duraciones({**DUR, "foco": 30, "descanso": 10})
    assert p.estado()["restante"] == 600
