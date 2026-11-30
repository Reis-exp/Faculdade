from io import BytesIO
from openpyxl import Workbook
from flask import send_file

from flask import Flask, render_template, request, redirect, url_for, flash,jsonify

app = Flask(__name__)

pacientes = []
proximo_id = 1
agenda_medicos = {
    "Dr. Carlos": ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30", "17:00"],
    "Dra. Helena": ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00"],
    "Dr. Marcos": ["08:00", "08:30", "09:00", "09:30", "10:00", "10:30", "11:30", "14:00", "14:30", "15:00"],
    "Dra. Sofia": ["08:00", "08:30", "09:00", "09:30", "10:00", "10:30", "11:30", "14:00", "14:30", "15:00"],
    "Dra. Mariana": ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00"],
    "Dr. Lucas": ["08:00", "08:30", "09:00", "09:30", "10:00", "10:30", "11:30", "14:00", "14:30", "15:00"]
}
medicos_atendimento = {
    "Emergência": ["Dr. Carlos", "Dra. Helena", "Dra. Mariana"],
    "Consulta Agendada": ["Dr. Marcos", "Dr. Lucas"],
    "Exame": ["Dra. Sofia"]
}
@app.route("/")
def inicio():

    idade_media = sum(int(p["idade"])for p in pacientes) / len(pacientes) if pacientes else 0
    mais_novo = min(pacientes, key=lambda p: int(p["idade"])) if pacientes else None
    mais_velho = max(pacientes, key=lambda p: int(p["idade"])) if pacientes else None
    busca_realizada = False
   
    return render_template("index.html", pacientes=pacientes, idade_media=idade_media, mais_novo=mais_novo, mais_velho=mais_velho, pacientes_exibidos=pacientes, busca_realizada=busca_realizada)


@app.route("/cadastro", methods=["POST"])
def cadastro():
    global proximo_id

    nome = request.form.get("nome")
    idade = request.form.get("idade")
    telefone = request.form.get("telefone")
    atendimento = request.form.get("atendimento")
    medico = request.form.get("medico")
    data = request.form.get("data")
    horario = request.form.get("horario")


    medicos_permitidos = medicos_atendimento.get(atendimento, [])

    if medico not in medicos_permitidos:
        flash("Médico inválido para o tipo de atendimento!", "danger")
        return redirect(url_for("inicio"))


    # Consultar horários permitidos
    allowed_times = agenda_medicos.get(medico, [])

    # Identificar horários ocupados
    booked = [
        p["horario"] for p in pacientes
        if p.get("medico") == medico
        and p.get("data") == data
        and p.get("horario")
    ]

    # Calcular horários disponíveis
    available = [t for t in allowed_times if t not in booked]

    # Validar disponibilidade
    if horario not in available:
        flash("Horário indisponível! Escolha outro horário.", "danger")
        return redirect(url_for("inicio"))

    # Cadastrar paciente
    pacientes.append({
        "id": proximo_id,
        "nome": nome,
        "idade": idade,
        "telefone": telefone,
        "atendimento": atendimento,
        "medico": medico,
        "data": data,
        "horario": horario
    })


    proximo_id += 1

    print("Nova paciente cadastrada!")
    print(pacientes)

    return redirect(url_for("inicio"))

@app.route("/excluir/<int:id>", methods = ["POST"])
def excluir(id):
    global pacientes
    paciente_existe = any(p["id"] == id for p in pacientes)
    if paciente_existe:
        pacientes = [p for p in pacientes if p["id"] != id]
        flash(f"Paciente com ID {id} excluido com sucesso!!", "success")
    else:
        flash(f"Paciente com ID{id} não encontrado!!", "danger")
    return redirect(url_for("inicio"))

app.secret_key = "chave temporaria"


# vamos começar criando um local para armazenar os dados dos pacientes e seguir com uma sequencia de ID

@app.route("/buscar", methods = ["POST"])
def buscar():
    termo = request.form.get("nome","").strip().lower()
    
    encontrados = []
    
    for p in pacientes:
        if termo.casefold() in p ["nome"].casefold():
            encontrados.append(p)
    
    idade_media = sum(int(p["idade"]) for p in pacientes) / len(pacientes) if pacientes else 0

    mais_novo = min(pacientes, key=lambda p: int(p["idade"])) if pacientes else None

    mais_velho = max(pacientes, key=lambda p: int(p["idade"])) if pacientes else None
        
    busca_realizada = True
    
    return render_template(
    "index.html",
    pacientes_encontrados=encontrados,
    pacientes=pacientes,
    pacientes_exibidos=encontrados,
    idade_media=idade_media,
    mais_novo=mais_novo,
    mais_velho=mais_velho,
    busca_realizada=True
)




@app.route("/editar/<int:id>", methods = ["GET","POST"])

def editar(id):

    paciente = next((p for p in pacientes if p["id"] == id), None)

    if paciente:

        if request.method == "POST":
            nome = request.form.get("nome")
            idade = request.form.get("idade")
            telefone = request.form.get("telefone")
            
            paciente["nome"] = nome
            paciente["idade"] = idade
            paciente["telefone"] = telefone   

            flash(f"Paciente com ID {id} alterado!", "success")
            return redirect(url_for("inicio"))

        return render_template("editar.html", paciente=paciente)
    else:
        flash(f"Paciente com ID {id} não encontrado!", "danger")
        return redirect(url_for("inicio"))

        
@app.route("/horarios_disponiveis")
def horarios_disponiveis():

    medico = request.args.get("medico")
    data = request.args.get("data")

    allowed_times = agenda_medicos.get(medico, [])

    booked = [
        p["horario"] for p in pacientes
        if p.get("medico") == medico
        and p.get("data") == data
        and p.get("horario")
    ]

    available = [t for t in allowed_times if t not in booked]

    return jsonify(available)


@app.route("/relatorio", methods = ["POST"])
def relatorio():
    data_inicial = request.form.get("data_inicial")
    data_final = request.form.get("data_final")

    atendimentos = [
        p for p in pacientes if data_inicial <= p["data"] <= data_final
    ]
    if data_inicial > data_final:
        flash("A data inicial não pode ser maior que a data final!", "danger")
        return redirect(url_for("inicio"))
    
    if not atendimentos:
        flash("Nenhum atendimento encontrado nesse periodo!", "warning")
        return redirect(url_for("inicio"))


    planilha = Workbook()
    aba = planilha.active
    aba.title = "Relatório de atendimento"

    aba.append([
        "ID",
        "Nome",
        "Idade",
        "Telefone",
        "Atendimento",
        "Médico",
        "Data",
        "Horário"
    ])

    for p in atendimentos:
        aba.append([
            p["id"],
            p["nome"],
            p["idade"],
            p["telefone"],
            p["atendimento"],
            p["medico"],
            p["data"],
            p["horario"]
        ])
    arquivo = BytesIO()
    planilha.save(arquivo)
    arquivo.seek(0)

    return send_file(
        arquivo,
        as_attachment=True,
        download_name="relatorio_atendimentos.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/relatorios")
def pagina_relatorios():
    return render_template("relatorios.html")

if __name__ == "__main__":
    app.run(debug=True)