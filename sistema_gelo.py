import json
import os
from collections import defaultdict
from datetime import datetime

ARQUIVO = "compras_gelo.json"
ESTOQUE_ARQUIVO = "estoque_gelo.json"

def carregar_dados():
    if os.path.exists(ARQUIVO):
        with open(ARQUIVO, "r") as f:
            return json.load(f)
    return []

def salvar_dados(dados):
    with open(ARQUIVO, "w") as f:
        json.dump(dados, f, indent=4)

def carregar_estoque():
    if os.path.exists(ESTOQUE_ARQUIVO):
        with open(ESTOQUE_ARQUIVO, "r") as f:
            return json.load(f)
    # Se não existir, cria estoque zerado
    estoque = {
        "Morango": 0,
        "Melancia": 0,
        "Maçã Verde": 0,
        "Maracujá": 0,
        "Água de Coco": 0
    }
    salvar_estoque(estoque)
    return estoque

def salvar_estoque(estoque):
    with open(ESTOQUE_ARQUIVO, "w") as f:
        json.dump(estoque, f, indent=4)

def cadastrar_compra():
    os.system('cls')
    empresa = input("Nome da empresa: ")
    data_input = input("Data da compra (AAAA-MM-DD) [Enter para hoje]: ").strip()
    if data_input == "":
        data_compra = datetime.now().strftime("%Y-%m-%d")
    else:
        try:
            datetime.strptime(data_input, "%Y-%m-%d")
            data_compra = data_input
        except ValueError:
            print("Data inválida! Usando data de hoje.")
            data_compra = datetime.now().strftime("%Y-%m-%d")
    opcoes = {
        "1": "Morango",
        "2": "Melancia",
        "3": "Maçã Verde",
        "4": "Maracujá",
        "5": "Água de Coco"
    }
    gelos = []
    print("\nVocê pode adicionar vários tipos de gelo para a mesma compra.")
    while True:
        print("\nTipos de gelo disponíveis:")
        print("1. Morango")
        print("2. Melancia")
        print("3. Maçã Verde")
        print("4. Maracujá")
        print("5. Água de Coco")
        escolha = input("Escolha o tipo de gelo (1-5) ou ENTER para finalizar: ")
        if escolha == "":
            break
        tipo_gelo = opcoes.get(escolha, "")
        if tipo_gelo == "":
            print("Opção inválida. Tente novamente.")
            continue
        try:
            quantidade = int(input(f"Quantidade de {tipo_gelo}: "))
            preco_unitario = float(input(f"Preço unitário do {tipo_gelo}: "))
        except ValueError:
            print("Valor inválido. Tente novamente.")
            continue
        gelos.append({
            "tipo_gelo": tipo_gelo,
            "quantidade": quantidade,
            "preco_unitario": preco_unitario,
            "total": quantidade * preco_unitario
        })
    if not gelos:
        print("Nenhum gelo selecionado. Compra cancelada.")
        return
    forma_pagamento = input("Forma de pagamento (PIX, Dinheiro, Cartão): ")
    status_pagamento = input("Status (Pago / Não pago): ")
    total_geral = sum(g["total"] for g in gelos)
    compra = {
        "empresa": empresa,
        "itens": gelos,
        "total": total_geral,
        "forma_pagamento": forma_pagamento,
        "status_pagamento": status_pagamento,
        "data": data_compra
    }
    dados = carregar_dados()
    dados.append(compra)
    salvar_dados(dados)
    estoque = carregar_estoque()
    for gelo in gelos:
        tipo = gelo["tipo_gelo"]
        if estoque.get(tipo, 0) < gelo["quantidade"]:
            print(f"\n❌ Estoque insuficiente de {tipo}! Compra cancelada.")
            return
    for gelo in gelos:
        tipo = gelo["tipo_gelo"]
        estoque[tipo] -= gelo["quantidade"]
    salvar_estoque(estoque)
    print("\n✅ Compra cadastrada com sucesso!\n")

def listar_compras():
    os.system('cls')
    dados = carregar_dados()
    if not dados:
        print("\n❌ Nenhuma compra registrada.")
        return

    for i, compra in enumerate(dados, 1):
        print(f"\n📦 Compra {i}")
        print(f"Empresa: {compra['empresa']}")
        print("Itens comprados:")
        for item in compra.get("itens", []):
            print(f"  - {item['tipo_gelo']}: {item['quantidade']} x R$ {item['preco_unitario']:.2f} = R$ {item['total']:.2f}")
        print(f"Total: R$ {compra['total']:.2f}")
        print(f"Forma de Pagamento: {compra['forma_pagamento']}")
        print(f"Status: {compra['status_pagamento']}")

def remover_compra():
    os.system('cls')
    dados = carregar_dados()
    if not dados:
        print("\n❌ Nenhuma compra registrada.")
        return
    listar_compras()
    try:
        idx = int(input("\nDigite o número da compra que deseja remover: "))
        if 1 <= idx <= len(dados):
            removida = dados.pop(idx - 1)
            salvar_dados(dados)
            print(f"\n✅ Compra da empresa '{removida['empresa']}' removida com sucesso!")
        else:
            print("Número inválido.")
    except ValueError:
        print("Entrada inválida.")

def marcar_como_pago():
    os.system('cls')
    dados = carregar_dados()
    if not dados:
        print("\n❌ Nenhuma compra registrada.")
        return
    nao_pagas = [c for c in dados if c['status_pagamento'].lower() != "pago"]
    if not nao_pagas:
        print("\n✅ Todas as compras já estão pagas.")
        return
    print("\nCompras não pagas:")
    for i, compra in enumerate(nao_pagas, 1):
        print(f"{i}. Empresa: {compra['empresa']} | Total: R$ {compra['total']:.2f} | Status: {compra['status_pagamento']}")
    try:
        idx = int(input("\nDigite o número da compra que deseja marcar como paga: "))
        if 1 <= idx <= len(nao_pagas):
            compra_real = nao_pagas[idx - 1]
            for c in dados:
                if c == compra_real:
                    c['status_pagamento'] = "Pago"
                    break
            salvar_dados(dados)
            print("\n✅ Compra marcada como paga!")
        else:
            print("Número inválido.")
    except ValueError:
        print("Entrada inválida.")

def cadastrar_estoque():
    os.system('cls')
    estoque = carregar_estoque()
    print("\nCadastro/Atualização de Estoque de Gelo:")
    for tipo in estoque.keys():
        try:
            qtd = int(input(f"Quantidade de {tipo} em estoque: "))
            estoque[tipo] = qtd
        except ValueError:
            print("Valor inválido, mantendo valor anterior.")
    salvar_estoque(estoque)
    print("\n✅ Estoque atualizado com sucesso!\n")

def ver_estoque():
    os.system('cls')
    estoque = carregar_estoque()
    print("\n📦 Estoque atual de gelos:")
    for tipo, qtd in estoque.items():
        print(f"- {tipo}: {qtd}")

def movimentar_estoque():
    os.system('cls')
    estoque = carregar_estoque()
    print("\nMovimentação de Estoque de Gelo:")
    print("1. Adicionar ao estoque")
    print("2. Retirar do estoque")
    escolha = input("Escolha a opção (1-Adicionar, 2-Retirar): ")
    if escolha not in ["1", "2"]:
        print("Opção inválida!")
        return
    for tipo in estoque.keys():
        try:
            qtd = int(input(f"Quantidade de {tipo} para {'adicionar' if escolha == '1' else 'retirar'}: "))
            if escolha == "1":
                estoque[tipo] += qtd
            else:
                if qtd > estoque[tipo]:
                    print(f"Não há estoque suficiente de {tipo}. Mantendo valor anterior.")
                else:
                    estoque[tipo] -= qtd
        except ValueError:
            print("Valor inválido, mantendo valor anterior.")
    salvar_estoque(estoque)
    print("\n✅ Estoque movimentado com sucesso!\n")

def levantamento_empresa():
    os.system('cls')
    dados = carregar_dados()
    empresa = input("Digite o nome da empresa para o levantamento: ").strip().lower()
    resumo = defaultdict(lambda: defaultdict(lambda: {"quantidade": 0, "total": 0.0}))
    for compra in dados:
        if compra["empresa"].strip().lower() == empresa:
            # Tenta pegar o mês/ano da compra pelo campo "data", se existir, senão usa o mês atual
            data = compra.get("data")
            if data:
                try:
                    mes_ano = datetime.strptime(data, "%Y-%m-%d").strftime("%m/%Y")
                except Exception:
                    mes_ano = "Desconhecido"
            else:
                mes_ano = "Desconhecido"
            for item in compra.get("itens", []):
                tipo = item["tipo_gelo"]
                resumo[mes_ano][tipo]["quantidade"] += item["quantidade"]
                resumo[mes_ano][tipo]["total"] += item["total"]
    if not resumo:
        print("\nNenhuma compra encontrada para essa empresa.")
        return
    print(f"\nLevantamento de compras da empresa '{empresa}':")
    for mes, tipos in resumo.items():
        print(f"\nMês: {mes}")
        for tipo, info in tipos.items():
            print(f"  - {tipo}: {info['quantidade']} unidades | Total gasto: R$ {info['total']:.2f}")

def menu():
    while True:
        print("\n=== SISTEMA DE VENDAS DE GELO ===")
        print("1. Cadastrar nova compra")
        print("2. Listar compras")
        print("3. Remover compra")
        print("4. Marcar compra como paga")
        print("5. Cadastrar/Atualizar estoque")
        print("6. Ver estoque")  # <-- nova opção
        print("7. Movimentar estoque")
        print("8. Levantamento por empresa")  # <-- nova opção
        print("9. Levantamento de compras por empresa")
        print("10. Sair")
        opcao = input("Escolha uma opção: ")

        if opcao == "1":
            cadastrar_compra()
        elif opcao == "2":
            listar_compras()
        elif opcao == "3":
            remover_compra()
        elif opcao == "4":
            marcar_como_pago()
        elif opcao == "5":
            cadastrar_estoque()
        elif opcao == "6":
            ver_estoque()  # <-- chama a função de ver estoque
        elif opcao == "7":
            movimentar_estoque()
        elif opcao == "8":
            levantamento_empresa()  # <-- chama a nova função de levantamento
        elif opcao == "9":
            levantamento_empresa()
        elif opcao == "10":
            print("Saindo...")
            break
        else:
            print("Opção inválida!")

menu()