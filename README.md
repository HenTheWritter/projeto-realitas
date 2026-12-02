# Projeto Realitas — Sistema de apoio a Ordem Paranormal RPG

Aplicação de terminal desenvolvida em Python, com persistência local em arquivos CSV gerenciados pelo Pandas. O sistema reúne cadastro de agentes, campanhas, fichas, perícias, inventário, rituais, rolagens, bestiário, combate e ferramentas para o mestre.

## Requisitos

- Python 3.11 ou superior.
- Pandas (instalado pelo `requirements.txt`).
- Windows, Linux ou macOS com terminal.

Não é necessário instalar ou configurar um banco de dados externo. Os arquivos CSV ficam na pasta do projeto e são inicializados automaticamente quando necessário.

## Instalação e execução

Abra o terminal na pasta que contém `main.py` e execute:

```bash
python -m venv .venv
```

Ative o ambiente virtual:

**Windows (PowerShell):**
```powershell
.venv\\Scripts\\Activate.ps1
```

**Windows (Prompt de Comando):**
```bat
.venv\\Scripts\\activate.bat
```

**Linux/macOS:**
```bash
source .venv/bin/activate
```

Instale as dependências e inicie o sistema:

```bash
python -m pip install -r requirements.txt
python main.py
```

No Windows, se o comando `python` não estiver disponível, tente `py` no lugar dele.

## Funcionalidades e navegação

Depois de iniciar, o programa apresenta o menu principal. Com login, as opções são:

1. **Agentes:** cadastrar, listar, consultar, editar e excluir fichas.
2. **Campanhas:** criar campanhas, entrar usando código de convite e administrar participantes.
3. **Bestiário:** listar criaturas, filtrar por faixa de VD ou elemento e pesquisar por nome.
4. **Rituais:** consultar o catálogo e administrar os rituais conhecidos pelos agentes.
5. **Painel do Mestre:** consultar status, adicionar agentes à campanha e iniciar combates.
6. **Rolar Dados:** realizar rolagens livres ou testes usando atributos e perícias.
7. **Minha Conta:** administrar os dados da conta e encerrar a sessão.
0. **Sair.**

Sem login, o usuário pode fazer login, cadastrar uma conta ou acessar as opções públicas de rolagem, bestiário e catálogo de rituais.

## Fluxo recomendado para utilizar o sistema

1. Cadastre um usuário ou faça login.
2. Entre em **Agentes** e crie uma ficha. Informe nome, classe, NEX, atributos e demais dados solicitados.
3. Entre em **Campanhas** e crie uma campanha. O sistema registra o mestre e gera um código de convite.
4. Para incluir agentes de outros jogadores, eles devem primeiro entrar na campanha usando o código. O mestre pode então usar a opção de adicionar agentes à mesa. O proprietário também pode vincular seus próprios agentes, conforme as opções disponíveis no menu.
5. Abra o **Painel do Mestre**, selecione a campanha e utilize **Status em tempo real** para alterar PV, SAN ou PE dos agentes vinculados.
6. No gerenciador de combate, os agentes vinculados são incluídos automaticamente. O mestre escolhe as criaturas do bestiário e inicia a ordem de iniciativa.
7. Use **Rolar Dados** para executar rolagens livres ou testes de atributo/perícia.
8. No menu da campanha, o mestre pode acessar **Ver estatísticas da campanha** para consultar indicadores consolidados do grupo.

## Campanhas e permissões

O usuário que cria uma campanha é registrado como mestre. O acesso às operações exclusivas do mestre é validado pelo sistema. Jogadores podem ingressar com o código de convite e associar suas próprias fichas à campanha. O mestre pode vincular fichas próprias e de jogadores que já ingressaram na mesa, respeitando as verificações de propriedade e participação.

As relações entre campanhas, membros e agentes são mantidas nos CSV de relacionamento. A exclusão ou remoção de vínculos segue as regras implementadas nos módulos de campanhas.

## Painel do Mestre e recursos

No painel da campanha, o mestre pode consultar os agentes vinculados e alterar seus recursos:

- **PV:** Pontos de Vida.
- **SAN:** Sanidade.
- **PE:** Pontos de Esforço.

É possível definir o valor atual ou somar/subtrair uma quantidade. O valor final precisa permanecer entre zero e o máximo da ficha. As alterações válidas são gravadas imediatamente no arquivo `personagens.csv`; os valores máximos não são alterados.

O recurso pertence à ficha do agente. Portanto, caso o mesmo agente esteja em mais de uma campanha, o valor atual será compartilhado entre elas.

### Estatísticas da campanha

Na tela da campanha, o mestre encontra a opção **[9] Ver estatísticas da campanha**. O relatório apresenta:

- Quantidade de agentes vinculados e média de NEX.
- Soma da SAN atual e da SAN máxima do grupo.
- Diferença entre SAN máxima e atual, como indicador do estado presente das fichas.
- Ritual mais recorrente entre os rituais associados às fichas.
- Agente com maior Defesa cadastrada.
- Maior dano médio estimado entre as armas cadastradas no inventário, quando a expressão de dano puder ser interpretada (por exemplo, `2d6+3`).

**Limitações dos dados:** o sistema ainda não registra um histórico de eventos de dano, perda de SAN ou conjurações. Assim, a diferença de SAN não é um histórico real de sanidade perdida, e a contagem de rituais representa o repertório aprendido, não a frequência de uso durante sessões. O dano é uma estimativa matemática da expressão cadastrada, não o dano efetivamente causado em combate.

## Combate e iniciativa

1. Abra o Painel do Mestre e selecione uma campanha que você mestra.
2. Entre no gerenciador de combate. Os agentes vinculados são carregados automaticamente.
3. Selecione uma ou mais criaturas no bestiário, informe a quantidade e, quando solicitado, o bônus de iniciativa.
4. O sistema rola `max(1, AGI)d20`, escolhe o maior resultado e soma o bônus de iniciativa. Para AGI igual a zero, o código atual utiliza um d20.
5. A ordem é decrescente pelo resultado. Em caso de empate, são considerados AGI e bônus; persistindo o empate, a ordem de inclusão é preservada.
6. Durante o combate, o mestre pode avançar turnos, alterar recursos e consultar fichas de criaturas.
7. Ao encerrar, as alterações dos agentes permanecem salvas. A ordem de iniciativa, rodada, turno e PV temporários das criaturas não são persistidos.

A resolução de ataques, condições e efeitos permanece sob decisão do mestre; o módulo auxilia na organização da iniciativa e no acompanhamento de PV.

## Bestiário

O arquivo `ameacas.csv` armazena as ameaças utilizadas pelo catálogo e pelo gerenciador de combate. O menu permite listar, filtrar por VD, filtrar por elemento e pesquisar nomes.

O catálogo atualizado utiliza nomes de criaturas do universo de **Ordem Paranormal**, incluindo Zumbi de Sangue, Existido, Anárquico, Aberração de Carne, Parasita de Culpa, Aracnasita, Zumbi de Sangue Bestial e Enpap-X. O Cultista Fanático foi mantido como ameaça humana para preservar um exemplo de adversário não paranormal.

**Nota sobre os dados:** os nomes, elementos e conceitos das criaturas foram alinhados ao universo apresentado na Ordem Paranormal Wiki. Os números de PV, Defesa, atributos, ataques e habilidades presentes neste projeto são valores de adaptação para a implementação acadêmica e não devem ser tratados como transcrição oficial das fichas do livro de regras. Consulte as referências ao final para a identificação das criaturas.

## Estrutura dos arquivos de dados

Os CSV são lidos e gravados pelos módulos de persistência. Entre os principais arquivos estão:

- `personagens.csv`: fichas dos agentes.
- `usuarios.csv`: contas de acesso.
- `campanhas.csv`: campanhas cadastradas.
- `campanha_agentes.csv` e `campanha_membros.csv`: relacionamentos entre campanhas, agentes e membros.
- `ameacas.csv`: catálogo de ameaças paranormais e adversários.
- `rituais.csv` e `rituais_agente.csv`: catálogo e associação de rituais.
- `itens.csv` e `inventario.csv`: equipamentos e inventários.
- `sessao.txt`: identificação da sessão local, quando aplicável.

Não edite manualmente os cabeçalhos dos CSV enquanto o programa estiver em execução. Faça uma cópia de segurança antes de alterar ou remover arquivos de dados.

## Testes automatizados

Na pasta do projeto, execute:

```bash
python -m unittest discover -s tests -v
```

Os testes utilizam cópias temporárias dos CSV para verificar regras, permissões, validações, vínculos de agentes, atualização de recursos, iniciativa, combate, navegação dos menus e o fluxo integrado de agente → campanha → vínculo → alteração de status → rolagem → estatísticas. Assim, os testes não devem alterar os cadastros reais do projeto. Na versão atual, são **18 testes automatizados**.

## Organização do código

- `main.py`: inicialização, menu principal, fichas e rolagens.
- `persistencia.py`: leitura, gravação e inicialização dos arquivos CSV.
- `campanhas.py`: criação, participação e gerenciamento de campanhas.
- `ameacas.py`: filtros, consulta e exibição do bestiário.
- `combate.py`: participantes, iniciativa, turnos e combate.
- `mestre.py`: permissões e painel de recursos do mestre.
- `estatisticas.py`: indicadores consolidados das campanhas.
- `entradas.py`: validação de entradas do terminal.
- `prestigio.py`: patentes, prestígio e limites de categoria.
- `tests/test_realitas.py`: testes automatizados.

## Referências do bestiário

- [Ordem Paranormal Wiki — Bestiário](https://ordemparanormal.fandom.com/wiki/Besti%C3%A1rio): relação de criaturas e aparições no universo.
- [Ordem Paranormal Wiki — Zumbis de Sangue](https://ordemparanormal.fandom.com/wiki/Zumbis_de_Sangue): origem e características da criatura.
- [Ordem Paranormal Wiki — Anárquicos](https://ordemparanormal.fandom.com/wiki/An%C3%A1rquicos): classificação e características das criaturas de Energia.
- [Ordem Paranormal Wiki — Enpap-X](https://ordemparanormal.fandom.com/wiki/Enpap-X): origem e associação elemental.

A Wiki é uma fonte comunitária de consulta sobre o universo ficcional. Os valores numéricos adaptados do catálogo pertencem à implementação deste projeto.
