import math


def calcular_pressao_equilibrio_bar(temp_c: float, vol_alvo: float) -> float:
    """
    Aproximação da pressão de equilíbrio (em bar manométrico) usando a relação
    empírica de solubilidade de CO2 em cerveja em função da temperatura (°C).
    Ref.: P(psi) ≈ -16.6999 - 0.0101059*T + 0.00116512*T^2 + 0.173354*T*V + 4.24267*V - 0.0684226*V^2
    (com T em °F).
    """
    temp_f = (temp_c * 9.0 / 5.0) + 32.0
    v = vol_alvo
    psi = (
        -16.6999
        - 0.0101059 * temp_f
        + 0.00116512 * (temp_f ** 2)
        + 0.173354 * temp_f * v
        + 4.24267 * v
        - 0.0684226 * (v ** 2)
    )
    psi = max(psi, 1.0)
    return psi * 0.0689476


def bar_para_psi(bar: float) -> float:
    return bar * 14.5038


def estimar_co2_gramas(volume_l: float, vol_alvo: float, vol_residual: float = 0.8, pressao_servico_bar: float = 1.15) -> dict:
    """
    Estima o CO2 (em gramas) necessário para:
    - Carbonatar o volume de cerveja de vol_residual até vol_alvo
    - Extrair/servir o barril (preenchimento do volume a pressao_servico_bar)
    - Margem de purga/perdas
    """
    # ~1,96 g/L de CO2 gasoso em condições padrão; dissolução em volumes:
    # 1 volume de CO2 ≈ 1,96 g/L de cerveja (aprox. prático cervejeiro)
    delta_vol = max(0.0, vol_alvo - vol_residual)
    co2_carbonatacao_g = volume_l * delta_vol * 1.96

    # Extração (volume interno preenchido a pressão absoluta ~ pressao_servico_bar + 1)
    pressao_abs = max(1.0, pressao_servico_bar + 1.0)
    co2_extracao_g = volume_l * pressao_abs * 1.96

    # Margem operacional (purga inicial, conexões, resíduo)
    co2_margem_g = (co2_carbonatacao_g + co2_extracao_g) * 0.10

    return {
        "carbonatacao_g": round(co2_carbonatacao_g, 1),
        "extracao_g": round(co2_extracao_g, 1),
        "margem_g": round(co2_margem_g, 1),
        "total_g": round(co2_carbonatacao_g + co2_extracao_g + co2_margem_g, 1),
    }


def gerar_roteiro_carbonatacao(
    volume_l: float,
    temp_c: float,
    estilo: str = "American Light Lager",
    vol_alvo: float = 2.65,
    resistencia_pedra_bar: float = 0.20,
    modo: str = "rapido",  # "rapido" (1-2h) ou "lento" (24h)
) -> None:
    pressao_eq_bar = calcular_pressao_equilibrio_bar(temp_c, vol_alvo)
    pressao_pedra_alvo_bar = pressao_eq_bar + resistencia_pedra_bar

    # Fator de escala leve para volumes maiores (mais líquido para saturar)
    fator_volume = max(0.8, min(1.5, volume_l / 19.0))
    # Fator térmico (a 5°C absorve mais rápido que a 12°C, mais lento que a 0°C)
    fator_temp = max(0.75, min(1.6, 1.0 + (temp_c - 4.0) * 0.06))

    co2_info = estimar_co2_gramas(
        volume_l=volume_l,
        vol_alvo=vol_alvo,
        pressao_servico_bar=pressao_eq_bar,
    )

    print("=" * 68)
    print(f"ROTEIRO DE CARBONATAÇÃO COM PEDRA DIFUSORA (0,5 µm)")
    print("=" * 68)
    print(f"Estilo alvo           : {estilo}")
    print(f"Volume de cerveja     : {volume_l:.1f} L")
    print(f"Temperatura           : {temp_c:.1f} °C")
    print(f"Volumes de CO2 alvo   : {vol_alvo:.2f} vol")
    print(f"Pressão de equilíbrio : {pressao_eq_bar:.2f} bar ({bar_para_psi(pressao_eq_bar):.1f} PSI)")
    print(f"Resistência da pedra  : +{resistencia_pedra_bar:.2f} bar ({bar_para_psi(resistencia_pedra_bar):.1f} PSI)")
    print(f"Pressão pico na pedra  : {pressao_pedra_alvo_bar:.2f} bar ({bar_para_psi(pressao_pedra_alvo_bar):.1f} PSI)")
    print("-" * 68)
    print(f"Estimativa CO2 (apenas carbonatação) : ~{co2_info['carbonatacao_g']} g")
    print(f"Estimativa CO2 (extração/serviço)    : ~{co2_info['extracao_g']} g")
    print(f"Margem purga/perdas (~10%)           : ~{co2_info['margem_g']} g")
    print(f"Total estimado (carbonatar + servir) : ~{co2_info['total_g']} g")
    print("=" * 68)

    print("\nPASSO A PASSO:\n")
    print("1. Preparação e sanitização")
    print("   - Não toque na parte porosa de 0,5 µm com as mãos nuas.")
    print("   - Ferva por 10–15 min (ou sanitize com peracético/iodofor) e monte na tampa.")
    print("   - Confirme que a pedra ficará submersa perto do fundo do post-mix.")

    print("\n2. Teste de pressão de abertura (wetting pressure)")
    print(f"   - Suba lentamente a partir de 0 bar até vencer a resistência (~{resistencia_pedra_bar:.2f} bar).")

    if modo.lower() == "lento":
        tempo_est = int(round(18 * fator_volume * fator_temp))
        tempo_est = max(12, min(36, tempo_est))
        print("\n3. Carbonatação em rampa suave (modo 'esquece lá')")
        p1 = round(pressao_eq_bar * 0.6 + resistencia_pedra_bar, 2)
        print(f"   - Etapa A: {p1:.2f} bar ({bar_para_psi(p1):.1f} PSI) por 30 min (reduz espuma inicial).")
        print(f"   - Etapa B: {pressao_pedra_alvo_bar:.2f} bar ({bar_para_psi(pressao_pedra_alvo_bar):.1f} PSI) por ~{tempo_est} horas.")
    else:
        t_rampa = max(10, int(round(15 * fator_volume * fator_temp)))
        t_final = max(25, int(round(45 * fator_volume * fator_temp)))
        rampas = [0.35, 0.70, 1.00]
        print("\n3. Carbonatação acelerada por etapas (evita espuma excessiva)")
        for idx, p in enumerate(rampas, start=1):
            p_efetiva = min(p, pressao_pedra_alvo_bar)
            print(f"   - Rampa {idx}: {p_efetiva:.2f} bar ({bar_para_psi(p_efetiva):.1f} PSI) por {t_rampa} min.")
        print(
            f"   - Patamar final: {pressao_pedra_alvo_bar:.2f} bar ({bar_para_psi(pressao_pedra_alvo_bar):.1f} PSI) "
            f"por ~{t_final} min."
        )
        print("   - Opcional: dê leves balançadas no barril em pé para renovar o líquido ao redor da pedra.")

    print("\n4. Troca de linha e estabilização")
    print("   - Feche/desconecte o gás da tampa da pedra.")
    print(f"   - Conecte o CO2 ao pino IN normal em {pressao_eq_bar:.2f} bar ({bar_para_psi(pressao_eq_bar):.1f} PSI).")
    print("   - Deixe descansar na geladeira por 2 a 4 horas (idealmente até o dia seguinte).")

    print("\n5. Serviço e pós-uso")
    print("   - Sirva mantendo a pressão de equilíbrio (ajuste linha/compensador se espumar).")
    print("   - Deixe a pedra no barril até acabar (evita oxidação); ao esvaziar, lave em água quente + PBW.")


def main() -> None:
    print("Calculadora de Carbonatação com Pedra Difusora")
    volume_l = float(input("Volume de cerveja (litros) [ex.: 19]: ") or "19")
    temp_c = float(input("Temperatura da cerveja (°C) [ex.: 5]: ") or "5")
    vol_alvo = float(input("Volumes de CO2 alvo [ex.: 2.65]: ") or "2.65")
    resistencia = float(input("Resistência da pedra em bar [ex.: 0.20]: ") or "0.20")
    modo = (input("Modo ('rapido' ou 'lento') [rapido]: ") or "rapido").strip().lower()

    gerar_roteiro_carbonatacao(
        volume_l=volume_l,
        temp_c=temp_c,
        vol_alvo=vol_alvo,
        resistencia_pedra_bar=resistencia,
        modo=modo,
    )


if __name__ == "__main__":
    main()