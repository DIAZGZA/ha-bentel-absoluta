<p align="center">
  <img src="../custom_components/bentel_absoluta/brand/logo@2x.png" alt="Ha-Bentel for Home Assistant" width="520">
</p>

<h1 align="center">🛡️ Alarme Bentel Absoluta</h1>

<p align="center">
  Controla o teu alarme Bentel Absoluta a partir do Home Assistant<br>
  e vê na planta da tua casa que sensor está a detetar.
</p>

<p align="center">
  <a href="BENTEL.md">🇪🇸 Español</a> · <a href="BENTEL.en.md">🇬🇧 English</a> · <a href="BENTEL.fr.md">🇫🇷 Français</a> · <a href="BENTEL.it.md">🇮🇹 Italiano</a> · <a href="BENTEL.de.md">🇩🇪 Deutsch</a> · <b>🇵🇹 Português</b>
</p>

> [!IMPORTANT]
> Integração **não oficial**, sem relação com a Bentel. Usa-a como complemento: a sirene, o teclado e a aplicação da central continuam a ser o principal.

## ✨ Funções

- Armar e desarmar toda a casa ou cada partição: total, parcial ou sem atraso.
- Estado de cada zona, zonas em alarme e exclusão de zonas.
- Planta com os teus sensores, teclados e sirenes, e também sensores, câmaras e luzes de outras marcas, que se acendem ao detetar. Esses outros dispositivos só se veem: não disparam o alarme.
- Vista em direto: alterações imediatas durante 10 minutos, quando precisares.
- Histórico da central, uma entidade de evento e duas automações prontas.
- Código opcional para desarmar e, se quiseres, também para armar.

## 🚀 Instalação rápida

Precisas do [HACS](https://hacs.xyz) e do Home Assistant 2026.10 ou posterior.

1. Transfere a integração e **reinicia o Home Assistant**.

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DIAZGZA&repository=ha-bentel-absoluta&category=integration)
2. Fecha a aplicação da Bentel no telemóvel e adiciona a integração com o **número de série** e o **PIN** da central.

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bentel_absoluta)

**Vens da versão de CodeEcho-dev?** Remove-a só no HACS, não em *Dispositivos e serviços*, depois instala esta e reinicia. As definições e o histórico são mantidos.

## 🎛️ Cartão do painel

<p align="center"><img src="panel.png" alt="Card with the alarm, floor plan, partitions and sensors" width="720"></p>

Edita um painel, escolhe **Adicionar cartão** e procura **Bentel Absoluta**, ou usa:

```yaml
type: custom:bentel-absoluta-card
```

Para a planta, carrega em **Add your floor plan → Add images**, escolhe uma imagem por piso e depois toca em cada sensor e no seu lugar. A planta fica no teu Home Assistant e só os utilizadores com sessão iniciada a veem.

## 🎥 Gravar quando o alarme dispara

Em **Definições → Dispositivos e serviços → Bentel Absoluta → ⚙️** podes atribuir uma câmara a cada zona. Quando essa zona dispara, o Home Assistant grava-a e pode enviar o vídeo para uma pasta de rede (SMB), SFTP, FTP ou por e-mail. Escolhes a duração e a pasta local, `/media/bentel-absoluta` por predefinição, que tem de estar permitida no Home Assistant. As palavras-passe ficam no teu Home Assistant.

## 🎙️ Falar com a casa

Um botão no cartão liga para a central. Com a estação de áudio **AS100** podes ouvir e falar.

**O que precisas:**

- A central ligada a uma linha telefónica, ou a um adaptador SIP registado como extensão do teu PBX. Servem extensões **PJSIP** e **chan_sip**.
- O **atendedor automático** da central ativado.
- O PIN de um utilizador com permissão para usar o telefone. O do utilizador número 1 não serve.

| Como ligar | Precisa de |
|---|---|
| **A partir desta página, com SIP Core** | A integração [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration), o Home Assistant por **HTTPS** e uma extensão WebRTC para ti no PBX (Asterisk, Issabel ou FreePBX) |
| **Com outra aplicação SIP** | Uma aplicação SIP no telemóvel, registada no teu PBX |
| **Com o telefone** | Mais nada: liga para o número da casa |

**Configura-o** em **Definições → Dispositivos e serviços → Bentel Absoluta → ⚙️ → Talk to the house** e recarrega a página.

**Com SIP Core:** carrega em **Talk to the house**, escreve o PIN e escolhe **Listen** (ouvir) ou **Talk and listen** (falar e ouvir). O PIN não é guardado.

**Com outra aplicação ou com o telefone:** marca `#`, o PIN e `#`. Depois, `1` para ouvir, `2` para falar e ouvir ao mesmo tempo e `*` para desligar.

- No SIP Core, põe o endereço do teu PBX em `pbx_server` e, se não usas a aplicação Asterisk, o seu endereço `wss://` em `custom_wss_url`. O certificado tem de ser válido. Para a tua extensão WebRTC, o PJSIP é mais fácil.
- Dez PIN errados seguidos disparam o aviso de sabotagem.
- Não deixes que as chamadas de fora cheguem à extensão da central.

## 📞 Chamada pela Alexa

Quando o alarme dispara, um Echo da casa pode ligar a um contacto para ouvir e falar, com vídeo se tiver ecrã. Configura-o em **Opções → Call through Alexa** com o Alexa Media Player ou o Alexa Devices, e depois carrega em **Test the Alexa call**. A frase é o que dirias em voz alta no idioma do teu Echo, como `liga para Ana`.

Precisa da Internet e da Amazon, e nada confirma que a chamada foi feita: usa-a como extra, não em vez dos avisos. Se também usas a CRA Receptora, configura-a só numa das duas.

## 🧹 Apagar avisos e alarmes

**Clear notifications** esvazia a lista no Home Assistant; a central conserva o seu histórico. **Clear alarm memory**, só com a ligação local, pede à central que esqueça as zonas que dispararam. Desarma primeiro. Nenhum dos dois arma ou desarma nada.

## 🏠 Ligação local (sem Internet)

Se o módulo **ABS-IP** da central estiver na mesma rede que o Home Assistant, a nuvem não é necessária: fecha a aplicação e o BOSS, espera dois minutos, vai a **Definições → Dispositivos e serviços → Bentel Absoluta → ⋮ → Reconfigurar** e escreve o endereço IP (porta **3064**). As zonas são lidas a cada 5 segundos. Deixa o endereço vazio para voltares à nuvem.

A aplicação e o BOSS têm prioridade, por isso o alarme fica indisponível enquanto estiverem ligados. Os eventos não dizem quem armou. Nunca abras a porta 3064 à Internet: a ligação não é encriptada.

## 💡 Convém saber

- A central aceita **uma ligação de cada vez**. Com a vista em direto ativa, a aplicação não se consegue ligar.
- Sem a vista em direto, as zonas são lidas a cada 10 minutos (mínimo 2), por isso uma deteção breve não se vê. Os alarmes chegam, a cada 30 segundos.
- «Sem atraso» aparece como **Noite** no cartão de alarme normal do Home Assistant.
- Sem código, qualquer pessoa com acesso ao teu Home Assistant pode desarmar o alarme. O código não protege a exclusão de zonas.
- Sabotagem, bateria fraca e falta de corrente ainda não se distinguem: só o número de avisos.
- O diagnóstico retira o PIN, o código, o número de série e o nome, mas **inclui os nomes das tuas zonas**. Verifica o ficheiro antes de o partilhares.

## 🙏 Créditos

- Ligação local: protocolo ITv2 de [valerix85/bentelalarm_for_ha](https://github.com/valerix85/bentelalarm_for_ha), licença MIT.

Baseado no trabalho de **[CodeEcho-dev](https://github.com/CodeEcho-dev/ha-bentel-absoluta)**, que descobriu como comunicar com a central e criou a integração original.

Licença [GPL-3.0](../LICENSE). Bentel e Absoluta são marcas dos respetivos proprietários.
