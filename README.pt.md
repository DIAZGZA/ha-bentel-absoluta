<p align="center">
  <img src="custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarmes para o Home Assistant</h1>

<p align="center">
  Dois projetos num só repositório:<br>
  <b>controla o teu alarme Bentel Absoluta</b> e <b>cria a tua própria central recetora</b>.
</p>

<p align="center">
  <a href="README.md">🇪🇸 Español</a> · <a href="README.en.md">🇬🇧 English</a> · <a href="README.fr.md">🇫🇷 Français</a> · <a href="README.it.md">🇮🇹 Italiano</a> · <a href="README.de.md">🇩🇪 Deutsch</a> · <b>🇵🇹 Português</b>
</p>

> [!IMPORTANT]
> Projetos **não oficiais**, sem relação com a Bentel. Usa-os como complemento: a sirene, o teclado e a aplicação da central continuam a ser o principal. A CRA Receptora **não é uma central recetora certificada** e não chama a polícia.

## 🧭 De qual preciso?

| | 🛡️ Bentel Absoluta | 🚨 CRA Receptora |
|---|---|---|
| **Para que serve** | Armar, desarmar e ver o teu alarme Bentel | Receber e gerir os sinais de um ou mais alarmes |
| **Que alarmes** | Só Bentel Absoluta | Os que já estão no Home Assistant, ou que enviam SIA DC-09 ou Contact ID |
| **O que é** | Integração, instala-se com o HACS | Aplicação (antes «add-on») |
| **Precisas de** | HACS e Home Assistant 2026.10 ou posterior | Home Assistant OS |
| **Pasta** | [`custom_components/bentel_absoluta`](custom_components/bentel_absoluta) | [`cra_receptora`](cra_receptora) |
| **Manual** | [Abrir](docs/BENTEL.pt.md) | [Abrir](cra_receptora/DOCS.pt.md) |
| **Instalar** | [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration) | [![Install CRA Receptora](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=0f39764b_cra_receptora&repository_url=https%3A%2F%2Fgithub.com%2FDIAZGZA%2Fha-bentel-absoluta) |

São independentes: podes instalar só um.

## 🛡️ Bentel Absoluta

1. Carrega no botão HACS acima, transfere a integração e **reinicia o Home Assistant**.
2. Fecha a aplicação da Bentel no telemóvel e adiciona a integração com o **número de série** e o **PIN** da central.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

A planta da casa, a ligação local e o cartão do painel estão explicados no [manual](docs/BENTEL.pt.md).

## 🚨 CRA Receptora

Uma fila de alarmes por prioridade com plano de ação, contactos, câmaras, voz e supervisão. Nunca arma nem desarma uma central.

1. Carrega no botão de instalação acima, aceita o repositório e carrega em **Instalar**.
2. Carrega em **Iniciar** e ativa **Mostrar na barra lateral**.
3. Abre **CRA**, adiciona o primeiro assinante e faz um simulacro (**Simulacro**). O ecrã está em espanhol.

**Já a tinhas instalada a partir de HA-CRA-Alarmas?** Continua a funcionar, mas as novas versões sairão aqui. O Home Assistant trata-as como duas aplicações diferentes: passa os dados com **Ajustes → Exportar / Importar** (versão 0.5.0 ou posterior em ambas). Usam as mesmas portas: para a antiga antes de iniciar a nova.

A receção por SIA DC-09 e por linha telefónica só foi testada com uma central simulada e um Asterisk real. O Fibro é experimental: os eventos são lidos, mas não podem ser confirmados à central.

## 🔗 Usar os dois

Com uma Bentel Absoluta, instala os dois: a integração lê a central e a CRA Receptora recebe dela o alarme, a zona e o utilizador. Com **BOSS ABS Install**, a CRA pode ainda **comandar a central partilhando a sua única sessão ITv2** (bridge): põe o mesmo token nos dois e ativa `absoluta_bridge` na CRA.

### 🧩 Como a integração se liga (escolhes ao instalar)

A central só admite **uma sessão ITv2 de cada vez**, por isso ao adicionar a integração escolhes como lê a central. Podes mudar depois sem perder nada:

| Modo | Pede | A sessão ITv2? | Ao mesmo tempo que o add-on? |
|---|---|---|---|
| **Nuvem** | Número de série + PIN | Ninguém a ocupa | ✅ Sim |
| **Rede de casa** | IP da central + PIN | A integração | ❌ BOSS a pedido |
| **Bridge (BOSS)** | O token do add-on (**descoberto sozinho**) | O add-on, partilhada | ✅ Sim |

No modo **bridge**, o add-on, a integração e a CRA funcionam **ao mesmo tempo**: o add-on mantém a sessão e a integração lê-a. A câmara da zona continua a ser gravada ao disparar; o registo detalhado de eventos fica a cargo da CRA via Fibro.

### 🧭 Um único painel «Bentel»

A integração adiciona **uma só entrada «Bentel»** na barra lateral, com três separadores: **Bentel Absoluta** (o principal, o alarme e a planta), **CRA** e **ABS** (os add-ons embebidos). A barra não fica cheia com três ícones: ao atualizar, as entradas da CRA e do ABS são recolhidas sob «Bentel» automaticamente e **sem perder dados** (reversível a partir de cada add-on).

### 💾 Cópias de segurança

- **Integração:** um botão no painel «Bentel» para **descarregar e restaurar** a planta e as definições (câmaras, destinos, voz/Alexa).
- **BOSS ABS Install:** um botão **Cópia de segurança** (separador Configuração) que descarrega o instantâneo da configuração de instalador.
- **CRA Receptora:** exportar/importar assinantes e histórico, com palavra-passe opcional.

Todas contêm dados sensíveis (códigos, palavras-passe): guarda-as em lugar seguro.

## 🙏 Créditos e licenças

- **Bentel Absoluta:** [GPL-3.0](LICENSE). Baseado no trabalho de [CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta). Ligação local: protocolo ITv2 de [valerix85](https://github.com/valerix85/bentelalarm_for_ha) (MIT).
- **CRA Receptora:** [MIT](cra_receptora/LICENSE).

Bentel, Absoluta, DSC e Home Assistant são marcas dos respetivos proprietários.
