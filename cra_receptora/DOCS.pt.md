<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/logo.png" alt="CRA Receptora for Home Assistant" width="480">

# 🚨 Manual da CRA Receptora

<a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.md">🇪🇸 Español</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.en.md">🇬🇧 English</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.fr.md">🇫🇷 Français</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.it.md">🇮🇹 Italiano</a> · <a href="https://github.com/DIAZGZA/ha-bentel-absoluta/blob/main/cra_receptora/DOCS.de.md">🇩🇪 Deutsch</a> · <b>🇵🇹 Português</b>

A tua própria central recetora de alarmes, dentro do Home Assistant. Os ecrãs estão em espanhol, por isso este manual usa os nomes espanhóis dos botões com o seu significado.

| Quero… | Secção |
|---|---|
| Experimentá-la em cinco minutos | 🚀 Começar |
| Usar um alarme que já tenho no Home Assistant | 🏠 Alarme do Home Assistant |
| Ligar uma central pela rede | 🌐 Central pela rede |
| Ligar uma central pela linha telefónica | ☎️ Linha telefónica |
| Ver a casa ou falar com ela | 📷 Câmaras e 🎙️ Voz |
| Acender luzes ou outra coisa com um alarme | 📱 Avisos e automações |

> [!IMPORTANT]
> Não é uma central recetora certificada. Usa-a como complemento: não substitui um serviço de segurança contratado nem chama a polícia.

## 🚀 Começar

1. Inicia a aplicação e abre **CRA** na barra lateral. Só os administradores do Home Assistant a veem.
2. Em **Abonados** (assinantes), carrega em **Añadir abonado** (adicionar assinante). Um assinante é uma central.
3. Escolhe como chega o sinal e guarda.
4. Carrega em **Simulacro** para veres como se comporta.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/monitor.png" alt="Fila de incidentes, com dados inventados" width="760">

## 🏠 Alarme do Home Assistant

1. Em **Cómo llega la señal** (como chega o sinal), escolhe **Por Home Assistant**.
2. Marca os alarmes na lista.
3. Se for uma Bentel Absoluta com a integração `ha-bentel-absoluta`, marca também essa caixa. Assim chegam a zona e o utilizador.

O número de assinante és tu que o inventas.

## 🌐 Central pela rede

Para centrais que enviam SIA ou Contact ID pela Internet. Programa na central:

| Dado | Valor |
|---|---|
| Protocolo | SIA DC-09 (também aparece como SIA-IP ou SIA sobre IP) |
| Formato | SIA-DCS ou ADM-CID |
| Endereço | O IP do Home Assistant |
| Porta | 9500, TCP ou UDP |
| Número de assinante | O mesmo que puseres aqui |
| Chave AES | A mesma que puseres aqui |
| Teste periódico | Mais curto do que a supervisão do assinante |

Para AES-128, a chave tem 32 dígitos hexadecimais ou 16 carateres, consoante a central. São aceites as duas formas.

> [!WARNING]
> Se a central estiver noutra casa, usa sempre encriptação e abre no router do Home Assistant só a porta 9500. Sem chave, qualquer pessoa que conheça o número de assinante poderia enviar sinais falsos.

O Nginx Proxy Manager não é necessário.

### 🔎 Se não chegar nada

Vê **Señales rechazadas** (sinais rejeitados) no separador **Comunicaciones**:

| Motivo | O que fazer |
|---|---|
| Número não registado | Carrega em **Dar de alta** (registar) |
| A chave não coincide | Escreve-a de novo nos dois lados |
| A hora não está certa | Acerta o relógio da central. O SIA DC-09 usa UTC |
| Chega sem encriptação | Ativa a encriptação na central ou tira a chave do assinante |

Se também não aparecer aí, o sinal não chega ao Home Assistant: verifica o IP, a porta e o router.

## 🖥️ Atender um alarme

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/gestion.png" alt="Gestão de um alarme, com dados inventados" width="760">

- **Monitor:** a fila de incidentes. Primeiro os que ninguém atende, depois por prioridade (1 alarme, 2 sem comunicação, 3 avaria) e, com igual prioridade, o mais antigo.
- **Atender** abre o ecrã com plano de ação, contactos por ordem, fotos, sinais, alarmes anteriores e diário.
- **Bitácora** (diário): guarda quem fez cada coisa e a que horas. Não se pode editar.
- **Cerrar incidencia** (fechar incidente) pede o resultado e um relatório. Tudo fica em **Histórico**.

O plano de ação e os contactos escrevem-se na ficha do assinante, um por linha.

## 📷 Câmaras

Serve qualquer câmara que já funcione no Home Assistant.

1. Na ficha do assinante, abre **Cámaras y voz** (câmaras e voz) e marca-as.
2. Se quiseres, escreve as zonas que cada uma vê. Essa câmara aparece primeiro e no aviso do telemóvel.

Cada alarme guarda cinco fotos por câmara em cerca de 20 segundos, até seis câmaras. Se uma câmara passar cinco minutos sem ligação, abre-se uma avaria. Não se grava vídeo.

As fotos não entram nas cópias de segurança, para estas não crescerem demasiado. Apagam-se com o seu incidente ao fim dos dias definidos em **Ajustes** (definições).

## 🎙️ Voz: falar com a casa

**Hablar con la casa** (falar com a casa) liga para o número da ficha:

- **SIP, a partir do Home Assistant:** precisa da integração [SIP Core](https://github.com/TECH7Fox/sipcore-hass-integration) ligada ao teu PBX: a aplicação [Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons) ou outro, como Issabel ou FreePBX. As extensões podem ser PJSIP ou chan_sip. Liga-se sem sair da CRA. Se o SIP Core não estiver carregado na página, abre-se o painel indicado nos **Ajustes** da CRA.
- **SIP, com outra aplicação:** abre a aplicação SIP do telemóvel.
- **Chamada telefónica:** para centrais com linha fixa ou GSM.

Se a casa tiver uma Bentel Absoluta com a estação de áudio AS100, a central atende e pede um PIN. Na janela da chamada, escreve-o e carrega em **Escuchar** (ouvir) ou **Hablar y escuchar** (falar e ouvir). O PIN não é guardado, e o do utilizador número 1 não serve por telefone. De outro telefone: `#`, o PIN, `#` e depois `1` para ouvir ou `2` para falar e ouvir. Com outras centrais, usa o **Teclado** da janela.

### Pôr a Alexa a ligar quando o alarme disparar

Um Echo da casa liga a um contacto, que pode ouvir e falar. Precisa da integração [Alexa Media Player](https://github.com/alandtse/alexa_media_player) no mesmo Home Assistant que a CRA.

1. Edita o assinante e abre **Cámaras y voz**.
2. Em **Llamar por Alexa al saltar la alarma**, escolhe um Echo **dessa casa** e escreve a frase.
3. Guarda e carrega em **Probar Alexa** (testar a Alexa) na ficha.

**A frase** é o que dirias em voz alta, sem «Alexa», no idioma do teu Echo:

| Queres | Experimenta |
|---|---|
| Chamada de voz (testada em espanhol com o Alexa Media Player) | `liga para Ana` |
| Videochamada, com um Echo com ecrã | `faz uma videochamada para Ana` |
| Que o contacto entre sem ninguém atender | `faz Drop In para Ana`, se deram autorização um ao outro na aplicação Alexa |

**Antes:** o contacto tem de estar em **Comunicar** na tua aplicação Alexa e ter as chamadas ativadas. Toca na aplicação Alexa dessa pessoa. Diz primeiro a frase em voz alta ao Echo: se assim não ligar, também não ligará daqui.

- Depende da Internet e da Amazon, e **não há forma de saber se a chamada foi feita**. Usa-a como extra, não em vez dos avisos do telemóvel.
- O Echo faz som ao ligar: quem estiver em casa ouve.
- A Amazon pode deixar de o permitir a qualquer momento.
- Não liga nos simulacros nem nas avarias. Fica anotado no diário.
- Se também a tiveres na integração Bentel Absoluta, configura-a **só numa das duas**. Caso contrário, ligariam as duas.

## ☎️ Linha telefónica (Contact ID)

A central julga que está a telefonar a uma central recetora. Um adaptador SIP transforma a sua linha numa chamada para o Asterisk, que a passa a esta aplicação. A central só recebe o tom de confirmação quando o sinal já está guardado.

```
Central ─ linha telefónica ─ adaptador SIP (FXS) ─ rede ─ Asterisk ─ CRA Receptora
```

### Passo 1. CRA Receptora

Em **Configuração → Rede**, põe `4573` na porta da linha telefónica e guarda. Não abras essa porta no router.

### Passo 2. O adaptador no Asterisk

Acrescenta a `pjsip_custom.conf`, com a tua própria palavra-passe:

```ini
[200]
type=endpoint
context=cra
disallow=all
allow=alaw
dtmf_mode=rfc4733
direct_media=no
rtp_symmetric=yes
force_rport=yes
auth=200
aors=200
[200]
type=auth
auth_type=userpass
username=200
password=MUDA_ISTO
[200]
type=aor
max_contacts=1
remove_existing=yes
```

### Passo 3. O número 900

No separador **Comunicaciones** da CRA, carrega em **Copiar** e cola o texto no fim de `extensions.conf`. Reinicia o Asterisk.

Se tiver havido um alarme e a central mantiver a chamada aberta, esse texto faz tocar a extensão 100 para poderes falar. Troca `100` pela tua.

### Passo 4. O adaptador

Utilizador `200`, codec `PCMA` (G.711 A) e tons DTMF por **RFC 2833**. Não uses «In-audio»: nos testes perdiam-se dígitos.

### Passo 5. A central

Número de telefone `900`, protocolo Contact ID e um código de cliente de quatro dígitos. Esse é o número de assinante.

### Passo 6. O assinante

Marca **Aceptar también Contact ID por la línea telefónica** (aceitar também Contact ID pela linha telefónica).

### 🔎 Verificar

Faz um teste a partir da central e vê **Comunicaciones → Línea telefónica**:

| Resultado | O que verificar |
|---|---|
| A central não enviou nenhum tom | Não ouve a saudação ou usa outro protocolo |
| Chegam tons, mas com erros | RFC 2833 e o codec do adaptador |
| Assinante não registado | O código da central, e se a caixa está marcada |

Se o mesmo alarme chegar também pelo Home Assistant ou pela rede nos dois minutos seguintes, fica anotado sem avisar de novo.

> [!CAUTION]
> Não abras as portas do Asterisk no router. Para o usares de fora, liga-te por VPN.

O adaptador, o router e o Home Assistant devem estar numa UPS.

## 📡 Supervisão

Se um assinante passar mais minutos do que os indicados sem enviar nada, abre-se um incidente **Sin comunicación** (sem comunicação). Fecha-se sozinho quando volta. Depois de um reinício há dois minutos de margem.

## 📱 Avisos e automações

Em **Ajustes** podes escolher os telemóveis que recebem os alarmes e as perdas de comunicação. Com câmaras, o alarme leva a imagem do momento. As avarias não avisam o telemóvel.

Também são lançados dois eventos. Este exemplo acende uma luz com cada alarme novo:

```yaml
triggers:
  - trigger: event
    event_type: cra_receptora_incidencia
    event_data:
      tipo: alarma
      nueva: true
actions:
  - action: light.turn_on
    target:
      entity_id: light.pasillo
```

<details>
<summary><b>Dados de cada evento</b></summary>

- `cra_receptora_evento`: cada sinal. Dados: `numero`, `nombre`, `categoria`, `texto`, `zona`, `usuario`, `area`, `codigo`, `fin` e `prueba`.
- `cra_receptora_incidencia`: cada alteração de um incidente. Dados: `numero`, `nombre`, `tipo` (`alarma`, `averia` ou `conexion`), `estado`, `texto`, `nueva` e `prueba`.

</details>

## 🧪 Fibro (experimental)

O Fibro é um protocolo fechado. Isto é o que funciona com uma Bentel ABS-IP sem encriptação:

| Mensagem da central | Estado |
|---|---|
| Saudação e supervisão | ✅ Respondidas corretamente |
| Eventos Contact ID | ✅ Entendidos, guardados e avisados |
| Confirmação dos eventos | 🔎 Parcial: a central sabe que o pacote chegou, mas repete o evento e pode indicar falha do recetor |
| Mensagens encriptadas | ❌ Não se entendem |

Com uma central real, **nenhuma das 50 respostas testadas confirmou o evento**. Entretanto a central repete cada evento e faz esperar os outros: podem chegar com **vários minutos de atraso**. Serve para ver os eventos, não para vigiar uma casa.

1. Na central, aponta o recetor para o IP do Home Assistant, porta **3061 UDP**, protocolo Contact ID sobre Fibro, **sem encriptação** e com a supervisão ativa.
2. Na central, marca **Recetor** nos eventos que queres receber.
3. Só para os testes, desativa na central as opções de **cancelar eventos do recetor** ao desarmar: apagam os eventos que aguardam confirmação.
4. Regista aqui o assinante com **o mesmo número** que tem na central e sem chave de encriptação.

### Responder à central

Em **Comunicaciones**, carrega em **Empezar a escuchar** (começar a escutar) e marca **Contestar a la central** (responder à central). Com cada evento, o recetor tenta várias respostas até acertar. Então aparece `evento confirmado con «…»` no registo e nas capturas.

Se a encontrares, abre um aviso no GitHub com essa linha: servirá para todos.

O ficheiro de **Descargar capturas** (transferir capturas) não leva endereços IP, mas pode levar o número de assinante e um identificador da central. Não o publiques sem o verificares.

> [!CAUTION]
> Enquanto não receber a confirmação correta, a central pode indicar falha do recetor e **recusar-se a armar**. Não uses o Fibro como única via de aviso nem com uma central que esteja a proteger algo.

## 🔒 Dados guardados

Tudo fica no Home Assistant e entra nas suas cópias de segurança, incluindo as chaves de encriptação, os endereços e os telefones dos contactos. Guarda essas cópias num lugar seguro.

### Passar os dados para outro recetor

Serve para mudar de equipamento, ou para passar da aplicação do antigo repositório HA-CRA-Alarmas para a de ha-bentel-absoluta. As duas têm de estar na versão 0.5.0 ou posterior. Usa o navegador de um computador: a aplicação móvel pode não transferir o ficheiro.

1. No recetor antigo, abre **Ajustes → Exportar**, põe uma palavra-passe e transfere o ficheiro.
2. **Para o antigo.** Os dois usam as mesmas portas e não podem funcionar ao mesmo tempo.
3. Inicia o novo, abre **Ajustes → Importar**, escolhe o ficheiro e escreve a palavra-passe.
4. Lê o resumo e aceita.
5. Faz um simulacro e confirma que chegam os sinais. Depois podes desinstalar o antigo e apagar o ficheiro.

<img src="https://raw.githubusercontent.com/DIAZGZA/ha-bentel-absoluta/main/docs/cra/traspaso.png" alt="Exportar e importar no separador Ajustes" width="760">

- Se já existir um assinante com o mesmo número, **é substituído pelo do ficheiro**. Os outros não mudam.
- As definições são substituídas pelas do ficheiro, exceto a escuta Fibro, que fica desligada.
- As fotos não são transferidas.
- Se exportares **sem palavra-passe**, o ficheiro não leva as chaves de encriptação e terás de as escrever de novo. Até lá, esses assinantes aceitam sinais sem encriptação.

> [!CAUTION]
> O ficheiro leva endereços e telefones. Apaga-o quando terminares.

## 💬 Ajuda

Se algo falhar, abre um aviso no [GitHub](https://github.com/DIAZGZA/ha-bentel-absoluta/issues) com o que aparecer no separador **Registo**. Tira antes chaves, telefones, endereços e números de assinante.

Feito para o [Home Assistant](https://www.home-assistant.io). Projeto não oficial: o nome e o logótipo do Home Assistant são marcas da Open Home Foundation.
