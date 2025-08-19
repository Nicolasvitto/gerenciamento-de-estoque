import json
import os
import tempfile
from datetime import datetime
from collections import defaultdict
import ttkbootstrap as tb
from tkinter import messagebox, simpledialog

# Configs de arquivos
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PEDIDOS_FILE = os.path.join(BASE_DIR, "pedidos_gelo.json")
ESTOQUE_FILE = os.path.join(BASE_DIR, "estoque_gelo.json")

TIPOS_GELO = ["Morango", "Melancia", "Maçã Verde", "Maracujá", "Água de Coco"]

# ---------- DataStore central ----------
class DataStore:
    @staticmethod
    def _garantir(path, default):
        if not os.path.exists(path):
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(default, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print("Erro criando arquivo", path, e)

    @staticmethod
    def _carregar(path, default):
        DataStore._garantir(path, default)
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default

    @staticmethod
    def _salvar_atomico(path, dados):
        dirpath = os.path.dirname(path) or "."
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, dir=dirpath, prefix=".tmp") as tf:
                json.dump(dados, tf, indent=2, ensure_ascii=False)
                tmp = tf.name
            os.replace(tmp, path)
        except Exception as e:
            try:
                if 'tmp' in locals() and os.path.exists(tmp):
                    os.remove(tmp)
            except Exception:
                pass
            messagebox.showerror("Erro", f"Falha ao salvar {os.path.basename(path)}: {e}")

    # Pedidos
    @staticmethod
    def carregar_pedidos():
        return DataStore._carregar(PEDIDOS_FILE, [])

    @staticmethod
    def salvar_pedidos(pedidos):
        DataStore._salvar_atomico(PEDIDOS_FILE, pedidos)

    # Estoque
    @staticmethod
    def carregar_estoque():
        default = {t: 0 for t in TIPOS_GELO}
        return DataStore._carregar(ESTOQUE_FILE, default)

    @staticmethod
    def salvar_estoque(estoque):
        DataStore._salvar_atomico(ESTOQUE_FILE, estoque)

# ---------- UI base ----------
class CardDialog(tb.Toplevel):
    def __init__(self, master, title, width=700, height=480):
        super().__init__(master)
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.transient(master)
        self.grab_set()
        self.container = tb.Frame(self, padding=10)
        self.container.pack(expand=True, fill="both")

# ---------- Aplicação principal ----------
class EstoqueApp(tb.Window):
    def __init__(self):
        super().__init__(themename="flatly")
        self.title("Distribuidora de Gelos — Estoque & Pedidos")
        self.geometry("1000x620")
        self._build_ui()

    def _build_ui(self):
        top = tb.Frame(self, padding=10)
        top.pack(fill="x")
        tb.Label(top, text="Distribuidora de Gelos", font=("Segoe UI", 18, "bold")).pack(side="left")
        tb.Button(top, text="Relatórios", bootstyle="info", command=self._abrir_relatorios).pack(side="right", padx=6)
        tb.Button(top, text="Atualizar Tudo", bootstyle="secondary", command=self._refresh_all).pack(side="right", padx=6)

        main = tb.PanedWindow(self, orient="horizontal")
        main.pack(expand=True, fill="both", padx=10, pady=8)

        # painel esquerdo: pedidos
        left = tb.Frame(main, padding=8)
        main.add(left, weight=3)

        fb = tb.Frame(left)
        fb.pack(fill="x", pady=(0,6))
        tb.Label(fb, text="Filtrar / Buscar:", font=("Segoe UI", 10)).pack(side="left")
        self.filtro_var = tb.StringVar()
        tb.Entry(fb, textvariable=self.filtro_var).pack(side="left", padx=6, fill="x", expand=True)
        tb.Button(fb, text="Aplicar", bootstyle="info", command=self._aplicar_filtro).pack(side="left", padx=4)
        tb.Button(fb, text="Novo Pedido", bootstyle="primary", command=self._novo_pedido).pack(side="left", padx=4)
        tb.Button(fb, text="Gerenciar Estoque", bootstyle="secondary", command=self._gerenciar_estoque).pack(side="left", padx=4)

        self.tree_pedidos = tb.Treeview(left, columns=("empresa","data","total","status","pagamento"), show="headings", height=25)
        for col, txt, w in [("empresa","Empresa",220), ("data","Data",90), ("total","Total (R$)",120), ("status","Status",110), ("pagamento","Pagamento",120)]:
            self.tree_pedidos.heading(col, text=txt)
            self.tree_pedidos.column(col, width=w, anchor="center")
        self.tree_pedidos.pack(expand=True, fill="both")
        self.tree_pedidos.bind("<<TreeviewSelect>>", lambda e: self._mostrar_detalhes_selecionado())

        lb = tb.Frame(left)
        lb.pack(fill="x", pady=(6,0))
        tb.Button(lb, text="Marcar Pago", bootstyle="success", command=self._marcar_pago).pack(side="left", padx=4)
        tb.Button(lb, text="Alterar Método", bootstyle="warning", command=self._alterar_metodo).pack(side="left", padx=4)
        tb.Button(lb, text="Remover Pedido", bootstyle="danger", command=self._remover_pedido).pack(side="left", padx=4)

        # painel direito: detalhes + estoque + indicadores
        right = tb.Frame(main, padding=8)
        main.add(right, weight=2)

        tb.Label(right, text="Detalhes do Pedido", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.tree_itens = tb.Treeview(right, columns=("tipo","qtd","preco","total"), show="headings", height=8)
        for col, txt, w in [("tipo","Tipo",180), ("qtd","Qtd",60), ("preco","Preço",120), ("total","Total",120)]:
            self.tree_itens.heading(col, text=txt)
            self.tree_itens.column(col, width=w, anchor="center")
        self.tree_itens.pack(fill="x", pady=(4,8))

        self.lbl_total_sel = tb.Label(right, text="Total do pedido selecionado: R$ 0.00", font=("Segoe UI", 11, "bold"))
        self.lbl_total_sel.pack(anchor="w", pady=(0,8))

        # Indicadores mês
        tb.Separator(right, orient="horizontal").pack(fill="x", pady=6)
        tb.Label(right, text="Indicadores", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.lbl_total_mes = tb.Label(right, text="Total recebido (mês): R$ 0.00", font=("Segoe UI", 10))
        self.lbl_total_mes.pack(anchor="w")
        self.lbl_aberto_mes = tb.Label(right, text="Total em aberto (mês): R$ 0.00", font=("Segoe UI", 10))
        self.lbl_aberto_mes.pack(anchor="w")

        tb.Separator(right, orient="horizontal").pack(fill="x", pady=6)
        tb.Label(right, text="Estoque Atual", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.tree_estoque = tb.Treeview(right, columns=("tipo","qtd"), show="headings", height=6)
        self.tree_estoque.heading("tipo", text="Tipo")
        self.tree_estoque.heading("qtd", text="Qtd")
        self.tree_estoque.column("tipo", width=180)
        self.tree_estoque.column("qtd", width=80, anchor="center")
        self.tree_estoque.pack(fill="x", pady=(4,6))

        tb.Button(right, text="Atualizar Estoque", bootstyle="secondary", command=self._refresh_estoque).pack(anchor="e")

        # inicializa dados
        self._refresh_all()

    # ---------- operações UI ----------
    def _refresh_all(self):
        self._refresh_pedidos()
        self._refresh_estoque()
        self._refresh_indicadores()

    def _refresh_pedidos(self):
        self.pedidos = DataStore.carregar_pedidos()
        for i in self.tree_pedidos.get_children():
            self.tree_pedidos.delete(i)
        for p in self.pedidos:
            self.tree_pedidos.insert("", "end", values=(
                p.get("empresa",""),
                p.get("data",""),
                f"{float(p.get('total',0.0)):.2f}",
                p.get("status_pagamento",""),
                p.get("forma_pagamento","")
            ))

    def _refresh_estoque(self):
        self.estoque = DataStore.carregar_estoque()
        for i in self.tree_estoque.get_children():
            self.tree_estoque.delete(i)
        for t in TIPOS_GELO:
            self.tree_estoque.insert("", "end", values=(t, self.estoque.get(t,0)))

    def _refresh_indicadores(self):
        pedidos = DataStore.carregar_pedidos()
        mes_atual = datetime.now().strftime("%m/%Y")
        total_pago = 0.0
        total_aberto = 0.0
        for p in pedidos:
            try:
                mes = datetime.strptime(p.get("data",""), "%Y-%m-%d").strftime("%m/%Y")
            except Exception:
                mes = None
            if mes != mes_atual:
                continue
            if p.get("status_pagamento","").strip().lower() == "pago":
                total_pago += float(p.get("total",0.0))
            else:
                total_aberto += float(p.get("total",0.0))
        self.lbl_total_mes.config(text=f"Total recebido ({mes_atual}): R$ {total_pago:.2f}")
        self.lbl_aberto_mes.config(text=f"Total em aberto ({mes_atual}): R$ {total_aberto:.2f}")

    def _aplicar_filtro(self):
        termo = self.filtro_var.get().strip().lower()
        self._refresh_pedidos()
        if not termo:
            return
        for iid in list(self.tree_pedidos.get_children()):
            vals = self.tree_pedidos.item(iid, "values")
            if termo not in str(vals[0]).lower():
                self.tree_pedidos.delete(iid)

    def _novo_pedido(self):
        FazerPedidoDialog(self).wait_window()
        self._refresh_all()

    def _gerenciar_estoque(self):
        estoque = DataStore.carregar_estoque()
        CadastrarEstoqueDialog(self, estoque).wait_window()
        self._refresh_all()

    def _mostrar_detalhes_selecionado(self):
        sel = self.tree_pedidos.selection()
        for i in self.tree_itens.get_children():
            self.tree_itens.delete(i)
        self.lbl_total_sel.config(text="Total do pedido selecionado: R$ 0.00")
        if not sel:
            return
        iid = sel[0]
        idx = self.tree_pedidos.index(iid)
        if idx >= len(self.pedidos):
            return
        ped = self.pedidos[idx]
        total = 0.0
        for it in ped.get("itens", []):
            total += float(it.get("total", 0.0))
            self.tree_itens.insert("", "end", values=(it.get("tipo_gelo",""), it.get("quantidade",0), f"{float(it.get('preco_unitario',0.0)):.2f}", f"{float(it.get('total',0.0)):.2f}"))
        self.lbl_total_sel.config(text=f"Total do pedido selecionado: R$ {total:.2f}")

    def _marcar_pago(self):
        sel = self.tree_pedidos.selection()
        if not sel:
            messagebox.showwarning("Selecione um pedido")
            return
        iid = sel[0]; idx = self.tree_pedidos.index(iid)
        pedidos = DataStore.carregar_pedidos()
        if idx >= len(pedidos):
            messagebox.showerror("Erro", "Dados desatualizados. Atualize a lista.")
            self._refresh_pedidos()
            return
        pedidos[idx]["status_pagamento"] = "Pago"
        DataStore.salvar_pedidos(pedidos)
        messagebox.showinfo("Sucesso", "Pedido marcado como pago.")
        self._refresh_all()

    def _alterar_metodo(self):
        sel = self.tree_pedidos.selection()
        if not sel:
            messagebox.showwarning("Selecione um pedido")
            return
        iid = sel[0]; local_idx = self.tree_pedidos.index(iid)
        metodos = ["PIX","Dinheiro","Cartão"]

        dlg = CardDialog(self, "Alterar Método", width=360, height=160)
        tb.Label(dlg.container, text="Escolha novo método:", font=("Segoe UI", 12)).pack(pady=8)

        def aplicar(m):
            try:
                pedidos = DataStore.carregar_pedidos()
                escolhido = _localizar_registro(pedidos, self.pedidos, local_idx)
                if escolhido is None:
                    messagebox.showerror("Erro", "Registro não encontrado. Atualize a lista.")
                    dlg.destroy(); return
                pedidos[escolhido]["forma_pagamento"] = m
                DataStore.salvar_pedidos(pedidos)
                messagebox.showinfo("Sucesso", f"Método alterado para {m}")
                dlg.destroy()
                self._refresh_all()
            except Exception as e:
                messagebox.showerror("Erro", f"Falha ao alterar método: {e}")
                dlg.destroy()

        btnf = tb.Frame(dlg.container)
        btnf.pack(pady=6)
        for m in metodos:
            tb.Button(btnf, text=m, width=10, bootstyle="primary", command=lambda mm=m: aplicar(mm)).pack(side="left", padx=6)
        tb.Button(dlg.container, text="Cancelar", bootstyle="secondary-outline", command=dlg.destroy).pack(pady=6)

    def _remover_pedido(self):
        sel = self.tree_pedidos.selection()
        if not sel:
            return
        if not messagebox.askyesno("Confirmar", "Remover pedido selecionado?"):
            return
        iid = sel[0]; idx = self.tree_pedidos.index(iid)
        pedidos = DataStore.carregar_pedidos()
        if idx >= len(pedidos):
            messagebox.showerror("Erro", "Dados desatualizados. Atualize a lista.")
            self._refresh_pedidos()
            return
        rem = pedidos.pop(idx)
        # pergunta devolução ao estoque
        if rem.get("itens"):
            if messagebox.askyesno("Restaurar estoque", "Deseja devolver itens deste pedido ao estoque?"):
                estoque = DataStore.carregar_estoque()
                for it in rem.get("itens", []):
                    tipo = it.get("tipo_gelo")
                    try:
                        qtd = int(it.get("quantidade",0))
                    except Exception:
                        qtd = 0
                    estoque[tipo] = estoque.get(tipo,0) + qtd
                DataStore.salvar_estoque(estoque)
        DataStore.salvar_pedidos(pedidos)
        messagebox.showinfo("Sucesso", "Pedido removido.")
        self._refresh_all()

    def _abrir_relatorios(self):
        RelatoriosDialog(self).wait_window()
        self._refresh_all()

# ---------- util helpers ----------
def _localizar_registro(arquivo_list, view_list, view_idx):
    """
    Tenta localizar um registro correspondente em arquivo_list ao item view_list[view_idx].
    Retorna índice em arquivo_list ou None.
    """
    if view_idx >= len(view_list):
        return None
    alvo = view_list[view_idx]
    chave_alvo = (alvo.get("empresa",""), alvo.get("data",""), round(float(alvo.get("total",0.0)),2))
    for i, r in enumerate(arquivo_list):
        try:
            if (r.get("empresa",""), r.get("data",""), round(float(r.get("total",0.0)),2)) == chave_alvo:
                return i
        except Exception:
            continue
    # fallback: nenhum encontrado
    return None

# ---------- Dialogs de pedidos ----------
class FazerPedidoDialog(CardDialog):
    def __init__(self, master):
        super().__init__(master, "Fazer Pedido", width=760, height=560)
        self.estoque = DataStore.carregar_estoque()
        self.itens = []
        self._build()

    def _build(self):
        tb.Label(self.container, text="Empresa:", font=("Segoe UI", 12)).pack(anchor="w")
        self.empresa_var = tb.StringVar()
        tb.Entry(self.container, textvariable=self.empresa_var).pack(fill="x", pady=(0,8))

        tb.Label(self.container, text="Data (AAAA-MM-DD):", font=("Segoe UI", 12)).pack(anchor="w")
        self.data_var = tb.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        tb.Entry(self.container, textvariable=self.data_var).pack(fill="x", pady=(0,8))

        self.tree_itens = tb.Treeview(self.container, columns=("tipo","qtd","preco","total"), show="headings", height=8)
        for col,txt,w in [("tipo","Tipo",240),("qtd","Qtd",80),("preco","Preço unit.",120),("total","Total",120)]:
            self.tree_itens.heading(col, text=txt)
            self.tree_itens.column(col, width=w, anchor="center")
        self.tree_itens.pack(fill="both", pady=(6,8))

        btns = tb.Frame(self.container)
        btns.pack(fill="x")
        tb.Button(btns, text="Adicionar Item", bootstyle="secondary", command=self._adicionar_item).pack(side="left", padx=6)
        tb.Button(btns, text="Remover Item", bootstyle="danger-outline", command=self._remover_item).pack(side="left", padx=6)

        tb.Label(self.container, text="Forma de pagamento:", font=("Segoe UI", 12)).pack(anchor="w", pady=(8,0))
        self.forma_var = tb.StringVar(value="PIX")
        tb.Combobox(self.container, values=["PIX","Dinheiro","Cartão"], state="readonly", textvariable=self.forma_var).pack(fill="x", pady=(0,8))

        tb.Label(self.container, text="Status de pagamento:", font=("Segoe UI", 12)).pack(anchor="w", pady=(6,0))
        self.status_var = tb.StringVar(value="Não pago")
        tb.Combobox(self.container, values=["Pago","Não pago"], state="readonly", textvariable=self.status_var).pack(fill="x", pady=(0,8))

        self.total_label = tb.Label(self.container, text="Total do pedido: R$ 0.00", font=("Segoe UI", 12, "bold"))
        self.total_label.pack(pady=(10,6))

        rod = tb.Frame(self.container)
        rod.pack(side="bottom", fill="x")
        tb.Button(rod, text="Salvar Pedido", bootstyle="success", command=self._salvar_pedido).pack(side="right", padx=6)
        tb.Button(rod, text="Fechar", bootstyle="secondary-outline", command=self.destroy).pack(side="right")

    def _adicionar_item(self):
        dlg = AdicionarItemPedidoDialog(self)
        self.wait_window(dlg)
        if getattr(dlg, "item", None):
            it = dlg.item
            disponivel = self.estoque.get(it["tipo_gelo"], 0)
            if it["quantidade"] > disponivel:
                messagebox.showerror("Erro", f"Estoque insuficiente: {it['tipo_gelo']} (disponível {disponivel})")
                return
            self.itens.append(it)
            self._refresh_itens()

    def _remover_item(self):
        sel = self.tree_itens.selection()
        if not sel:
            return
        idx = self.tree_itens.index(sel[0])
        self.itens.pop(idx)
        self._refresh_itens()

    def _refresh_itens(self):
        for i in self.tree_itens.get_children():
            self.tree_itens.delete(i)
        total = 0.0
        for it in self.itens:
            total += float(it.get("total",0.0))
            self.tree_itens.insert("", "end", values=(it.get("tipo_gelo",""), it.get("quantidade",0), f"{float(it.get('preco_unitario',0.0)):.2f}", f"{float(it.get('total',0.0)):.2f}"))
        self.total_label.config(text=f"Total do pedido: R$ {total:.2f}")

    def _salvar_pedido(self):
        empresa = self.empresa_var.get().strip()
        if not empresa:
            messagebox.showerror("Erro", "Informe a empresa.")
            return
        if not self.itens:
            messagebox.showerror("Erro", "Adicione ao menos um item.")
            return
        data = self.data_var.get().strip()
        try:
            datetime.strptime(data, "%Y-%m-%d")
        except Exception:
            messagebox.showwarning("Aviso", "Data inválida. Usando hoje.")
            data = datetime.now().strftime("%Y-%m-%d")
        total = sum(float(x.get("total",0.0)) for x in self.itens)
        pedido = {"empresa": empresa, "itens": self.itens, "total": total, "forma_pagamento": self.forma_var.get(), "status_pagamento": self.status_var.get(), "data": data}

        pedidos = DataStore.carregar_pedidos()
        pedidos.append(pedido)
        DataStore.salvar_pedidos(pedidos)

        estoque = DataStore.carregar_estoque()
        for it in self.itens:
            estoque[it["tipo_gelo"]] = max(0, estoque.get(it["tipo_gelo"],0) - int(it["quantidade"]))
        DataStore.salvar_estoque(estoque)

        messagebox.showinfo("Sucesso", "Pedido salvo.")
        self.destroy()

class AdicionarItemPedidoDialog(CardDialog):
    def __init__(self, master):
        super().__init__(master, "Adicionar Item", width=360, height=280)
        self.item = None
        self._build()

    def _build(self):
        tb.Label(self.container, text="Tipo de Gelo:", font=("Segoe UI", 12)).pack(anchor="w")
        self.tipo_var = tb.StringVar(value=TIPOS_GELO[0])
        tb.Combobox(self.container, values=TIPOS_GELO, state="readonly", textvariable=self.tipo_var).pack(fill="x", pady=(0,8))
        tb.Label(self.container, text="Quantidade:", font=("Segoe UI", 12)).pack(anchor="w")
        self.qtd_var = tb.StringVar(value="1"); tb.Entry(self.container, textvariable=self.qtd_var).pack(fill="x", pady=(0,8))
        tb.Label(self.container, text="Preço unitário (R$):", font=("Segoe UI", 12)).pack(anchor="w")
        self.preco_var = tb.StringVar(value="0.00"); tb.Entry(self.container, textvariable=self.preco_var).pack(fill="x", pady=(0,8))
        rod = tb.Frame(self.container); rod.pack(side="bottom", fill="x")
        tb.Button(rod, text="Adicionar", bootstyle="success", command=self._confirm).pack(side="right", padx=6)
        tb.Button(rod, text="Cancelar", bootstyle="secondary-outline", command=self.destroy).pack(side="right")

    def _confirm(self):
        try:
            qtd = int(self.qtd_var.get()); preco = float(self.preco_var.get())
            if qtd <= 0 or preco < 0:
                raise ValueError
        except Exception:
            messagebox.showerror("Erro", "Quantidade/Preço inválidos.")
            return
        total = qtd * preco
        self.item = {"tipo_gelo": self.tipo_var.get(), "quantidade": qtd, "preco_unitario": preco, "total": total}
        self.destroy()

# ---------- Relatórios ----------
class RelatoriosDialog(CardDialog):
    def __init__(self, master):
        super().__init__(master, "Relatórios", width=700, height=520)
        self._build()

    def _build(self):
        pedidos = DataStore.carregar_pedidos()
        meses = sorted({_to_mes_ano(p.get("data","")) for p in pedidos if _to_mes_ano(p.get("data",""))}, reverse=True)
        if not meses:
            meses = [datetime.now().strftime("%m/%Y")]
        topf = tb.Frame(self.container); topf.pack(fill="x", pady=(0,8))
        tb.Label(topf, text="Mês:", font=("Segoe UI", 10)).pack(side="left")
        self.mes_sel = tb.StringVar(value=meses[0])
        tb.Combobox(topf, values=meses, textvariable=self.mes_sel, state="readonly").pack(side="left", padx=6)
        tb.Button(topf, text="Gerar", bootstyle="info", command=self._gerar).pack(side="left", padx=6)

        self.txt = tb.Text(self.container, height=24)
        self.txt.pack(expand=True, fill="both")
        self._gerar()

    def _gerar(self):
        mes = self.mes_sel.get()
        pedidos = DataStore.carregar_pedidos()
        resumo = defaultdict(lambda: {"pago":0.0,"deve":0.0})
        total_pago = total_deve = 0.0
        for p in pedidos:
            if _to_mes_ano(p.get("data","")) != mes:
                continue
            val = float(p.get("total",0.0))
            emp = p.get("empresa","").strip()
            if p.get("status_pagamento","").strip().lower() == "pago":
                resumo[emp]["pago"] += val; total_pago += val
            else:
                resumo[emp]["deve"] += val; total_deve += val
        out = [f"Relatório {mes}\nTotal recebido: R$ {total_pago:.2f}\nTotal em aberto: R$ {total_deve:.2f}\n", "Por empresa:"]
        for emp, v in sorted(resumo.items()):
            out.append(f"- {emp}: Pago R$ {v['pago']:.2f} | Em aberto R$ {v['deve']:.2f}")
        self.txt.delete("1.0","end"); self.txt.insert("end","\n".join(out))

def _to_mes_ano(data_str):
    try:
        return datetime.strptime(data_str, "%Y-%m-%d").strftime("%m/%Y")
    except Exception:
        return None



class CadastrarEstoqueDialog(CardDialog):
    def __init__(self, master, estoque):
        super().__init__(master, "Gerenciar Estoque", width=460, height=320)
        self.estoque = dict(estoque)
        self._build()

    def _build(self):
        tb.Label(self.container, text="Tipo de operação:", font=("Segoe UI",13)).pack(anchor="w")
        self.op_var = tb.StringVar(value="Definir")
        tb.Radiobutton(self.container, text="Definir quantidade", variable=self.op_var, value="Definir").pack(anchor="w")
        tb.Radiobutton(self.container, text="Adicionar (+)", variable=self.op_var, value="Adicionar").pack(anchor="w")
        tb.Radiobutton(self.container, text="Retirar (-)", variable=self.op_var, value="Retirar").pack(anchor="w")

        tb.Label(self.container, text="Tipo de gelo:", font=("Segoe UI",13)).pack(anchor="w", pady=(10,0))
        self.tipo_var = tb.StringVar(value=TIPOS_GELO[0])
        tb.Combobox(self.container, values=TIPOS_GELO, state="readonly", textvariable=self.tipo_var).pack(fill="x", pady=(0,8))

        tb.Label(self.container, text="Quantidade:", font=("Segoe UI",13)).pack(anchor="w", pady=(6,0))
        self.qtd_var = tb.StringVar(value="0")
        tb.Entry(self.container, textvariable=self.qtd_var).pack(fill="x", pady=(0,8))

        rod = tb.Frame(self.container)
        rod.pack(side="bottom", fill="x")
        tb.Button(rod, text="Executar", bootstyle="success", command=self._executar).pack(side="right", padx=6)
        tb.Button(rod, text="Fechar", bootstyle="secondary-outline", command=self.destroy).pack(side="right")

        # visão rápida do estoque atual
        tb.Separator(self.container).pack(fill="x", pady=6)
        tb.Label(self.container, text="Estoque atual (visual):", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.tree_preview = tb.Treeview(self.container, columns=("tipo","qtd"), show="headings", height=4)
        self.tree_preview.heading("tipo", text="Tipo")
        self.tree_preview.heading("qtd", text="Quantidade")
        self.tree_preview.column("tipo", width=220)
        self.tree_preview.column("qtd", width=120, anchor="center")
        self.tree_preview.pack(fill="x", pady=(6,0))
        self._refresh_preview()

    def _refresh_preview(self):
        estoque = DataStore.carregar_estoque()
        for i in self.tree_preview.get_children():
            self.tree_preview.delete(i)
        for t in TIPOS_GELO:
            self.tree_preview.insert("", "end", values=(t, estoque.get(t, 0)))

    def _executar(self):
        tipo = self.tipo_var.get()
        try:
            qtd = int(self.qtd_var.get())
        except Exception:
            messagebox.showerror("Erro", "Quantidade deve ser um número inteiro.")
            return
        if qtd < 0:
            messagebox.showerror("Erro", "Quantidade deve ser >= 0.")
            return
        op = self.op_var.get()
        atual = DataStore.carregar_estoque().get(tipo, 0)
        if op == "Definir":
            novo = qtd
        elif op == "Adicionar":
            novo = atual + qtd
        else:  # Retirar
            if qtd > atual:
                messagebox.showerror("Erro", f"Estoque insuficiente para {tipo}. Disponível: {atual}")
                return
            novo = atual - qtd
        estoque = DataStore.carregar_estoque()
        estoque[tipo] = novo
        DataStore.salvar_estoque(estoque)
        messagebox.showinfo("Sucesso", f"Estoque atualizado: {tipo} = {novo}")
        self._refresh_preview()

if __name__ == "__main__":
    app = EstoqueApp()
    app.mainloop()
