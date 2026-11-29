<div align="center">

<p><a href="README.md"><img src="https://img.shields.io/badge/%F0%9F%87%AC%F0%9F%87%A7%20English-161B22?style=for-the-badge&labelColor=07132D" alt="English"></a> <a href="README.es.md"><img src="https://img.shields.io/badge/%F0%9F%87%AA%F0%9F%87%B8%20Espa%C3%B1ol-161B22?style=for-the-badge&labelColor=07132D" alt="Español"></a> <a href="README.de.md"><img src="https://img.shields.io/badge/%F0%9F%87%A9%F0%9F%87%AA%20Deutsch-161B22?style=for-the-badge&labelColor=07132D" alt="Deutsch"></a> <a href="README.pt.md"><img src="https://img.shields.io/badge/%F0%9F%87%B5%F0%9F%87%B9%20Portugu%C3%AAs-00D9FF?style=for-the-badge&labelColor=07132D" alt="Português"></a> <a href="README.zh.md"><img src="https://img.shields.io/badge/%F0%9F%87%A8%F0%9F%87%B3%20%E4%B8%AD%E6%96%87-161B22?style=for-the-badge&labelColor=07132D" alt="中文"></a> <a href="README.pl.md"><img src="https://img.shields.io/badge/%F0%9F%87%B5%F0%9F%87%B1%20Polski-161B22?style=for-the-badge&labelColor=07132D" alt="Polski"></a> <a href="README.ru.md"><img src="https://img.shields.io/badge/%F0%9F%87%B7%F0%9F%87%BA%20%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-161B22?style=for-the-badge&labelColor=07132D" alt="Русский"></a></p>

<img src="docs/assets/ui/hero-pt.svg" alt="ISLAND CREW AI CALL CENTER" width="100%">
<!-- contador:inicio -->
<p align="center"><img src="https://komarev.com/ghpvc/?username=MAXIMILIANOGROSS-island-crew-ai-office&label=%F0%9F%91%81%20VISITAS&color=00d4ff&style=for-the-badge" alt="VISITAS"></p>
<!-- contador:fin -->

<a href="#a-what"><img src="docs/assets/ui/nav-pt-what.svg" alt="O QUE É" height="44"></a> <a href="#a-feat"><img src="docs/assets/ui/nav-pt-features.svg" alt="FUNÇÕES" height="44"></a> <a href="#a-shots"><img src="docs/assets/ui/nav-pt-shots.svg" alt="ECRÃS" height="44"></a> <a href="#a-dl"><img src="docs/assets/ui/nav-pt-download.svg" alt="DOWNLOAD" height="44"></a> <a href="#a-pbx"><img src="docs/assets/ui/nav-pt-arch.svg" alt="ARQUITETURA" height="44"></a> <a href="#a-hw"><img src="docs/assets/ui/nav-pt-hardware.svg" alt="HARDWARE" height="44"></a>

<h3>O teu escritório virtual de IA e central telefónica com rececionista de voz — no teu próprio computador.</h3>

<img src="docs/assets/banner-en.jpg" alt="Island Crew" width="100%">

<sub>Imagem promocional conceptual: os ecrãs e números são ilustrativos.</sub>

<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg"><img src="https://img.shields.io/badge/Descarregar%20para%20Mac-Apple%20silicon-00D9FF?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white" alt="Descarregar para Mac"></a>&nbsp;<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe"><img src="https://img.shields.io/badge/Descarregar%20para%20Windows-10%20%2F%2011-873DFF?style=for-the-badge&labelColor=07132D" alt="Descarregar para Windows"></a>

<img src="docs/assets/ui/ticker-pt.svg" alt="status" width="100%">
<img src="docs/assets/ui/pulse.svg" alt="" width="100%">

</div>

<a id="a-what"></a>

<img src="docs/assets/ui/section-pt-1.svg" alt="O QUE É" width="100%">

## ✨ O que é

O **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE** transforma o teu computador num **escritório virtual com IA** e numa **central telefónica com rececionista de voz**. Um CEO de IA e um orquestrador recebem as tuas instruções e repartem-nas por **16 departamentos e 53 agentes**; os agentes trabalham, pedem ajuda uns aos outros, as entregas são verificadas e tudo fica registado. Além disso, a **Maya** (extensão 100) atende as chamadas, percebe o que a pessoa precisa e passa-a ao especialista certo.

- 🏢 **Escritório completo**: CEO, orquestrador, tarefas, projetos, memória e conhecimento.
- 📞 **Central real** (Asterisk) com softphone e agentes de voz com transferências.
- 🔒 **Local e privado**: os dados ficam no teu computador; paragem de emergência e registo de auditoria.
- 🗣️ **Voz em espanhol, inglês e alemão** com respostas em streaming.
- 💶 **Software gratuito**: a nuvem usa planos gratuitos com limites.

<img src="docs/assets/ui/stats-pt.svg" alt="stats" width="100%">

<div align="center"><img src="docs/assets/equipo.jpg" alt="Island Crew" width="100%"></div>

<a id="a-how"></a>

<img src="docs/assets/ui/section-pt-2.svg" alt="COMO FLUI UMA CHAMADA" width="100%">

## 🧭 Como flui uma chamada

<img src="docs/assets/ui/pipeline-pt.svg" alt="pipeline" width="100%">

| 1️⃣ Alguém liga | 2️⃣ A Maya ouve e entende | 3️⃣ O agente certo resolve |
|---|---|---|
| Uma pessoa liga (hoje, pelo softphone interno). | A Maya transcreve, raciocina e responde com voz natural, no idioma de quem liga. | Se for preciso, transfere para um agente especialista com um resumo; o que fica por resolver torna-se uma tarefa. |

```mermaid
sequenceDiagram
  participant C as Quem liga
  participant A as Asterisk
  participant M as Maya
  participant D as Agente do departamento
  C->>A: Liga para a ext. 100
  A->>M: Áudio em tempo real (AudioSocket)
  M->>M: Voz → texto → IA → voz
  M-->>C: Responde com voz natural
  M->>D: Transfere com um resumo
  D-->>C: Continua a chamada
```

<a id="a-feat"></a>

<img src="docs/assets/ui/section-pt-3.svg" alt="FUNÇÕES E ESTADO" width="100%">

## ⚡ Funções e estado

<table>
<tr><td width="50%"><img src="docs/assets/ui/feature-pt-1.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-pt-2.svg" width="100%"></td></tr>
<tr><td width="50%"><img src="docs/assets/ui/feature-pt-3.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-pt-4.svg" width="100%"></td></tr>
<tr><td width="50%"><img src="docs/assets/ui/feature-pt-5.svg" width="100%"></td><td width="50%"><img src="docs/assets/ui/feature-pt-6.svg" width="100%"></td></tr>
</table>

| Função | Estado |
|---|---|
| Receção de chamadas (interna) | ✅ |
| Agente de IA Maya (ES / EN) | ✅ |
| Alemão numa chamada real | 🟡 testado só com vozes sintéticas |
| Relatórios e rastreabilidade (registo de chamadas, relatórios diários) | 🟡 |
| Conformidade RGPD (avisos de gravação, retenção) | 🟡 revisão legal pendente |
| E-mails com o resumo da chamada | 🟡 pronto; o envio precisa da tua caixa SMTP configurada |
| Agenda e marcações (convites .ics) | 🟡 marcadas quando a chamada termina |
| Chamadas de telefones externos (SIM / SIP) | 🔜 |
| Sincronização na nuvem | 🔜 |
| Hardware Island Crew | 🔜 conceito |

<sub>✅ disponível · 🟡 parcial · 🔜 em desenvolvimento / previsto</sub>

```mermaid
flowchart LR
  n0["<b>✅ Agora</b><br/>Escritório · 53 agentes · central interna · Maya ES/EN · instaladores para Mac e Windows"]
  n1["<b>🔜 A seguir</b><br/>Marcações ao vivo durante a chamada · número SIP para chamadas externas"]
  n2["<b>🔜 Hardware</b><br/>Caixa Island Crew com SIM/SIP"]
  n3["<b>🔜 Depois</b><br/>Revisão RGPD · sincronização na nuvem · edição para empresas"]
  n0 --> n1 --> n2 --> n3
  style n0 fill:#0B1B3F,color:#fff,stroke:#2BFF88
  style n1 fill:#0B1B3F,color:#fff,stroke:#00D9FF
  style n2 fill:#0B1B3F,color:#fff,stroke:#873DFF
  style n3 fill:#0B1B3F,color:#fff,stroke:#FFB52E
```

<a id="a-shots"></a>

<img src="docs/assets/ui/section-pt-4.svg" alt="CAPTURAS DE ECRÃ" width="100%">

## 📸 Capturas de ecrã

<table>
<tr>
<td width="50%"><img src="docs/assets/ui-crew-command.jpg" alt="Crew Command: o painel de controlo"><br><sub><b>Crew Command: o painel de controlo</b></sub></td>
<td width="50%"><img src="docs/assets/ui-conocimiento.jpg" alt="Conhecimento: documentos que os agentes citam"><br><sub><b>Conhecimento: documentos que os agentes citam</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-ceo.jpg" alt="CEO: chat que cria e atribui projetos"><br><sub><b>CEO: chat que cria e atribui projetos</b></sub></td>
<td width="50%"><img src="docs/assets/ui-monitor.jpg" alt="Monitor do sistema: CPU, RAM, modelos e serviços"><br><sub><b>Monitor do sistema: CPU, RAM, modelos e serviços</b></sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/ui-seguridad.jpg" alt="Segurança: paragem de emergência e permissões"><br><sub><b>Segurança: paragem de emergência e permissões</b></sub></td>
<td width="50%"><img src="docs/assets/ui-oficina-virtual.jpg" alt="Escritório virtual: departamentos e agentes"><br><sub><b>Escritório virtual: departamentos e agentes</b></sub></td>
</tr>
</table>

<table>
<tr><td width="50%"><img src="docs/assets/diseno-centralita-1.jpg" alt="Central: conversa com a cabra, estado do escritório e ações rápidas"><br><sub><b>Central: conversa com a cabra, estado do escritório e ações rápidas</b></sub></td><td width="50%"><img src="docs/assets/diseno-centralita-2.jpg" alt="Vista da conversa em direto"><br><sub><b>Vista da conversa em direto</b></sub></td></tr>
</table>

<div align="center"><img src="docs/assets/video.webp" alt="ISLAND CREW AI CALL CENTER" width="100%"></div>

<!-- crew:inicio -->

## 🐐 A Crew

<p align="center"><i>As cabras da Island Crew, ao balcão</i></p>

<table>
<tr><td width="33%" align="center"><img src="docs/assets/crew/cabra-curriculums.jpg" alt="A rever currículos" width="100%"><br><sub><b>A rever currículos</b></sub></td><td width="33%" align="center"><img src="docs/assets/crew/cabra-presenta.jpg" alt="A Island Crew apresenta-se" width="100%"><br><sub><b>A Island Crew apresenta-se</b></sub></td><td width="33%" align="center"><img src="docs/assets/crew/cabra-encargada.jpg" alt="A gerente do espaço" width="100%"><br><sub><b>A gerente do espaço</b></sub></td></tr>
</table>

<!-- crew:fin -->


<a id="a-dl"></a>

<img src="docs/assets/ui/section-pt-5.svg" alt="DOWNLOAD" width="100%">

## ⬇️ Downloads

<p align="center"><a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg"><img src="https://img.shields.io/badge/Descarregar%20para%20Mac-Apple%20silicon-00D9FF?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white"></a>&nbsp;<a href="https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe"><img src="https://img.shields.io/badge/Descarregar%20para%20Windows-10%20%2F%2011-873DFF?style=for-the-badge&labelColor=07132D"></a></p>

<img src="docs/assets/promo-centralita.jpg" alt="Island Crew Centralita" width="100%">

Versão **1.3.0**. O repositório é privado: precisas de acesso para descarregar.

| | |
|---|---|
| 🍎 **Mac (Apple silicon)** | [Island-Crew-IA-Call-Center-1.3.0.dmg](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-1.3.0.dmg) |
| 🪟 **Windows 10/11** | [Island-Crew-IA-Call-Center-Setup-1.3.0.exe](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/Island-Crew-IA-Call-Center-Setup-1.3.0.exe) |
| 🔐 SHA-256 | [SHA256.txt](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/download/v1.3.0/SHA256.txt) |

[➡️ Releases / v1.3.0](https://github.com/maximiliano-olmos-developer/island-crew-ai-office/releases/tag/v1.3.0)

> ⚠️ **O Windows não foi testado num PC real** e não inclui a central. Os instaladores não estão assinados: o macOS e o Windows podem avisar de um "programador não verificado".

<a id="a-pbx"></a>

<img src="docs/assets/ui/section-pt-6.svg" alt="ARQUITETURA" width="100%">

## 🏗️ Como está construída a central

O Asterisk **não funciona de forma nativa nem fiável no macOS**, por isso vive numa **VM Linux leve (Colima, 2 CPU · 2 GB)** no mesmo Mac. O escritório (FastAPI) corre no Mac e o Asterisk fala com ele por HTTP (registo e encaminhamento) e **AudioSocket** (áudio em tempo real).

```mermaid
flowchart LR
  SP["Softphone (Mac)<br/>ext 1001"] -- "SIP / RTP (UDP)" --> AST
  subgraph VM["VM Linux"]
    AST["Asterisk 20<br/>PJSIP · filas · correio de voz"]
  end
  AST -- "HTTP: registo e encaminhamento" --> API
  AST -- "AudioSocket TCP 9092<br/>áudio 8 kHz" --> AS
  subgraph Mac["Mac"]
    API["Escritório (FastAPI)"] --- AS["Servidor AudioSocket<br/>VAD → STT → LLM → TTS"]
  end
```

- **Asterisk 20** com PJSIP, filas, correio de voz e gravação opcional.
- **Rede vzNAT**: o softphone do Mac fala diretamente com a VM, sem reencaminhar portas UDP.
- **AudioSocket** em vez de um motor de voz adicional: o cérebro e as transferências já vivem no escritório.
- **Cada departamento** tem uma fila humana; se ninguém atender em 25 s, entra o seu **agente de voz de IA**.

<details>
<summary><b>☎️ Plano de numeração</b></summary>

| Ext. | Destino |
|---|---|
| 100 | Receção (Maya) |
| 101 | Direção |
| 200–950 | Departamentos |
| 0 | Uma pessoa (softphone do proprietário) |
| 1001–1099 | Softphones |
| *97 | Correio de voz |

</details>

<details>
<summary><b>🔀 O que um agente pode fazer durante uma chamada</b></summary>

- Transferir para outro agente de IA com um resumo.
- Consultar outro especialista sem transferir (máx. 3 por chamada).
- Passar a uma pessoa real se o softphone dela estiver ligado e dentro do horário.
- Criar um briefing com o que o cliente disse; o que não se sabe fica "pendente".
- Converter necessidades não atendidas numa tarefa de seguimento ao desligar.
- Se o departamento não estiver disponível: deixar recado e pedir que liguem de volta.

`scripts/test_telephony.sh` executa testes reais (A–I): registo SIP, chamada interna, receção com IA, transferência, departamento indisponível, chamadas simultâneas, IA em baixo, registo de chamadas e reinício. Nada é marcado como PASS só porque existe um ficheiro de configuração.

</details>

<details>
<summary><b>📞 Maya: a rececionista de voz</b></summary>

```
Telefone → Asterisk → AudioSocket (PCM 8 kHz) → VAD → STT → LLM (streaming) → TTS → quem liga
```

<img src="docs/assets/mascota.png" align="right" width="180" alt="Maya">

- **STT**: Whisper (Groq na nuvem, alternativa local MLX / faster-whisper), deteção automática ES/EN/DE.
- **Cérebro**: modelos na nuvem com rotação e alternativa local com Ollama.
- **Voz**: Kokoro / vozes do sistema; a primeira frase sai em streaming.
- **Robustez**: filtro de zumbido, deteção de fim de turno, cache de modelos aquecida.
- A Maya conhece o site (islandcrew.es) e explica como enviar um currículo.

</details>

<img src="docs/assets/ui/agents-pt.svg" alt="53 agentes por departamento" width="100%">

<details>
<summary><b>📋  Os 53 agentes por departamento</b></summary>

| Ext. | Departamento | Agentes |
|---|---|---|
| 100 | 📞 Receção | 1 |
| 101 | 🏛️ Direção | 2 |
| 200 | 📈 Vendas | 5 |
| 300 | 🛟 Suporte | 5 |
| 400 | 📣 Marketing | 7 |
| 410 | 📱 Redes sociais | 1 |
| 420 | 🎯 Anúncios | 1 |
| 430 | 🎨 Design e marca | 1 |
| 440 | 🎬 Vídeo | 1 |
| 500 | 💻 Desenvolvimento | 7 |
| 510 | 🌐 Web | 1 |
| 600 | 🔬 Investigação | 5 |
| 700 | 📋 Administração | 4 |
| 800 | 👥 RH | 4 |
| 900 | 💰 Finanças | 4 |
| 950 | ⚙️ Operações | 4 |

Total: 53 agentes. A Maya (ext. 100) transfere as chamadas com contexto.

</details>


<img src="docs/assets/ui/section-pt-7.svg" alt="TECNOLOGIA" width="100%">

## 🛠️ Tecnologia

<p align="center">
<img src="https://img.shields.io/badge/Python-FastAPI-3776AB?style=for-the-badge&labelColor=07132D&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/SQLite-armazenamento-003B57?style=for-the-badge&labelColor=07132D&logo=sqlite&logoColor=white" alt="SQLite">
<img src="https://img.shields.io/badge/Asterisk-20%20%C2%B7%20PJSIP-F68F1E?style=for-the-badge&labelColor=07132D" alt="Asterisk">
<img src="https://img.shields.io/badge/Colima-VM%20Linux-00D9FF?style=for-the-badge&labelColor=07132D" alt="Colima">
<img src="https://img.shields.io/badge/Ollama-IA%20local-873DFF?style=for-the-badge&labelColor=07132D&logo=ollama&logoColor=white" alt="Ollama">
<img src="https://img.shields.io/badge/Whisper-STT-FFB52E?style=for-the-badge&labelColor=07132D" alt="Whisper">
<img src="https://img.shields.io/badge/Kokoro-TTS-FF6B47?style=for-the-badge&labelColor=07132D" alt="Kokoro">
<img src="https://img.shields.io/badge/pywebview-desktop-00D9FF?style=for-the-badge&labelColor=07132D" alt="pywebview">
<img src="https://img.shields.io/badge/WebSocket-tempo%20real-873DFF?style=for-the-badge&labelColor=07132D" alt="WebSocket">
<img src="https://img.shields.io/badge/macOS-Apple%20silicon-FFB52E?style=for-the-badge&labelColor=07132D&logo=apple&logoColor=white" alt="macOS">
<img src="https://img.shields.io/badge/Windows-10%20%2F%2011-00D9FF?style=for-the-badge&labelColor=07132D" alt="Windows">
</p>

<a id="a-hw"></a>

<img src="docs/assets/ui/section-pt-8.svg" alt="HARDWARE" width="100%">

## 🔌 Em breve: o hardware

<p align="center"><img src="https://img.shields.io/badge/EM%20BREVE-v2-FFB52E?style=for-the-badge&labelColor=07132D" alt="EM BREVE"></p>

Estamos a desenhar uma **caixa Island Crew AI Call Center**: um dispositivo dedicado, sempre ligado, que executa a central e a Maya sem depender do teu computador, com suporte para **SIM e SIP** para receber chamadas de telefones externos. Está em **fase de design**: a imagem é um conceito, ainda não há unidades nem preço.

<div align="center">

<img src="docs/assets/hardware.jpg" alt="Hardware Island Crew" width="100%">

<sub>Conceito de hardware Island Crew (não é um produto disponível).</sub>

</div>

<a id="a-status"></a>

<img src="docs/assets/ui/section-pt-9.svg" alt="EXECUÇÃO E DOCUMENTAÇÃO" width="100%">

## 🧰 Execução e documentação

<details>
<summary><b>🚀 Instalar a partir do código</b></summary>

Abre o **Terminal** e cola:

```bash
cd ~/callcenter/ISLAND_CREW_AI_OFFICE && bash scripts/install.sh
```

- Voz (opcional): `bash scripts/install_voice.sh`
- Central: `bash scripts/install_telephony.sh` — ver `docs/TELEFONIA.md`

</details>

<details>
<summary><b>🖥️ Uso diário</b></summary>

Faz duplo clique no ícone **Island Crew IA CALL CENTER SOFTWARE AND HARDWARE**. Fechar a janela desliga o escritório de forma limpa.

| Ação | Comando |
|---|---|
| Iniciar (com janela) | `scripts/start.sh` |
| Executar como serviço 24/7 | `scripts/start.sh --sin-ventana` |
| Parar | `scripts/stop.sh` |
| Estado / saúde | `scripts/status.sh` |
| Cópia de segurança | `scripts/backup.sh` |
| Testes automáticos | `scripts/test.sh` |
| Testes reais da central | `scripts/test_telephony.sh` |

Endereço local: `http://127.0.0.1:8765` (acessível só a partir deste computador).

</details>

<details>
<summary><b>📦 O que inclui</b></summary>

- **Sede**: estado real de tarefas, agentes, chamadas e saúde.
- **CEO / Orquestrador**: objetivos por departamento com dependências e relatório final.
- **Agentes e departamentos**: equipa editável, ferramentas e permissões.
- **Tarefas e projetos**: quadro, marcos, aprovações e memória.
- **Chat interno** com a empresa, o CEO, um departamento ou um agente.
- **Conhecimento**: PDF/DOCX/TXT/MD com pesquisa e citações.
- **Memória** por empresa, agente, cliente e projeto.
- **Automatizações** e relatórios diários/semanais.
- **Segurança**: paragem de emergência, limites, permissões e registo de auditoria.

</details>

<details>
<summary><b>🧭 Limitações honestas</b></summary>

- As chamadas de telefones externos exigem um fornecedor SIP pago e um número (ver `docs/TELEFONIA.md`); não está configurado.
- O alemão só foi testado com vozes sintéticas.
- A Maya ainda não envia e-mails nem marca reuniões.
- O instalador de Windows não foi testado num PC real; o Windows não tem central.
- Revisão legal pendente de um componente de voz (espeak-ng, GPL-3.0) antes da distribuição comercial.

</details>

<details>
<summary><b>💶 Custos</b></summary>

Software 0 €; só eletricidade. A nuvem (Groq) usa o plano gratuito com limites. Um número de telefone público teria custos do operador.

</details>

<details>
<summary><b>📚 Documentação</b></summary>

`docs/ARQUITECTURA.md` · `docs/GUIA.md` · `docs/TELEFONIA.md` · `ESTADO.md`

</details>


<img src="docs/assets/ui/pulse.svg" alt="" width="100%">

<div align="center">

<img src="docs/assets/mascota.png" width="150" alt="Island Crew">

<sub><i>A tua ilha. O teu fluxo de trabalho. A tua crew.</i></sub>

Criado por **[Maximiliano Olmos Sánchez](https://www.linkedin.com/in/maximiliano-olmos-sanchez/)** para a Island Crew Marketing<br>
© 2026 [Maximiliano Olmos Sánchez](https://www.linkedin.com/in/maximiliano-olmos-sanchez/) para Island Crew Marketing · Todos os direitos reservados.<br>
**hola@islandcrew.es** · <b>Feito nas Ilhas Canárias 🌴</b>

</div>
