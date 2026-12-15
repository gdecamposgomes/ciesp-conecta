import shutil, os, time
from run import app
from pathlib import Path
from werkzeug.security import generate_password_hash


sim = ("sim", "ss", "s", "", None)
nao = ("nao", "não", "nn", "n", "ñ")

clear_feito = "⚠️"


def Clear():
    global clear_feito

    caminho = Path(__file__).resolve().parent

    pastas_alvo = {".vs", ".vscode", "__pycache__"}
    encontrou = False
    erros = []

    try:
        if not caminho.is_dir():
            print("Diretório do projeto não encontrado.")
            return

        for raiz, pastas, _ in os.walk(caminho, topdown=False):

            for pasta in pastas:

                if pasta in pastas_alvo:
                    alvo = Path(raiz) / pasta
                    encontrou = True

                    try:
                        print(f"Deletando: {alvo}")
                        shutil.rmtree(alvo)

                    except Exception as e:
                        erros.append(f"{alvo}: {e}")

        if not encontrou:
            print("Nenhuma pasta desnecessária encontrada.")

        if erros:
            print("\nAlguns diretórios não puderam ser removidos:")

            for erro in erros:
                print(erro)

            clear_feito = "⚠️"

        else:
            clear_feito = "✓"
            print("\nLimpeza concluída com sucesso!")

    except Exception as e:
        clear_feito = "⚠️"
        print(f"Erro durante a limpeza: {e}")

    print("\nPronto!")


def CriptografarSenha():

    senha = input("Digite a senha: ")

    if not senha:
        print("\nA senha não pode estar vazia.")
        return

    senha_criptografada = generate_password_hash(senha)

    print(f"\nSenha criptografada: {senha_criptografada}")


def Sair():

    print("Saindo do sistema.")
    time.sleep(0.75)

    os.system("cls" if os.name == "nt" else "clear")
    print("Saindo do sistema..")
    time.sleep(0.75)

    os.system("cls" if os.name == "nt" else "clear")
    print("Saindo do sistema...")
    time.sleep(0.75)

    os.system("cls" if os.name == "nt" else "clear")
    time.sleep(0.8)

    print("Tchau! Volte sempre!\n\n")
    time.sleep(1.2)


def Main():

    global clear_feito

    primeira_execucao = True

    while True:

        os.system("cls" if os.name == "nt" else "clear")

        if primeira_execucao:

            primeira_execucao = False

            opcao_inicial = input(
                """========================================

CIESP Conecta

Deseja realizar a limpeza de diretórios desnecessários?

S - Sim
N - Não

Opção: """
            ).strip().lower()

            os.system("cls" if os.name == "nt" else "clear")

            if opcao_inicial in sim:

                Clear()

                print("\n========================================")
                print("\nLimpeza finalizada!")

                time.sleep(2)

                input("\n<< Pressione ENTER para ir ao menu >>")

            elif opcao_inicial not in nao:

                print("Opção inválida. A limpeza inicial foi ignorada.")
                time.sleep(2)

        print(
            f"""========================================

CIESP Conecta

1. Clear (Limpar diretórios inúteis) {clear_feito}
2. Criptografar senha
3. Sair

========================================"""
        )

        try:
            opcao = int(input("\nO que deseja fazer? "))

        except ValueError:
            print("\nDigite uma opção numérica válida.")
            time.sleep(1.5)
            continue

        os.system("cls" if os.name == "nt" else "clear")

        match opcao:

            case 1:

                Clear()

                time.sleep(2)

                input("\n<< Pressione ENTER para voltar ao menu >>")

            case 2:

                CriptografarSenha()

                time.sleep(2)

                input("\n<< Pressione ENTER para voltar ao menu >>")

            case 3:

                Sair()
                break

            case _:

                print("Opção inválida. Escolha entre 1, 2 ou 3.")

                time.sleep(1.5)


if __name__ == "__main__":
    os.system("pip install -r requirements.txt")

    with app.app_context():
        Main()