/*
 * Notification Engine Builder - Material 3 Expressive Sidebar Panel
 * Pure ES6 Web Component using Shadow DOM + HA theme tokens.
 */
class NotificationEnginePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._activeTab = "test";
    this._config = null;
    this._scripts = [];
    this._availableActions = [];
    this._statusMsg = "";
    this._yamlExport = "";
    this._testResult = null;
    this._testPayload = {
      title: "Systemmeldung",
      message: "Testbenachrichtigung aus dem Builder",
      type: [],
      user: "",
      image: "",
      action: "",
      hide_action: false,
      critical: false,
      whatsapp_mode: "text",
      poll_question: "",
      poll_options_text: "",
      actions: [],
    };
    this._rendered = false;
    this._loading = false;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first && hass) {
      this._loadState();
    }
  }

  set narrow(val) {
    this._narrow = Boolean(val);
    if (this._rendered) {
      this._render();
    }
  }

  async _loadState() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    try {
      const res = await this._hass.callWS({ type: "notification_engine_builder/get_state" });
      this._config = res.config;
      this._scripts = res.scripts || [];
      this._availableActions = res.available_actions || [];
    } catch (err) {
      this._statusMsg = `Fehler beim Laden: ${err.message || err}`;
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _saveConfig() {
    if (!this._hass || !this._config) return;
    try {
      const res = await this._hass.callWS({
        type: "notification_engine_builder/save_config",
        config: this._config,
      });
      this._config = res.config;
      this._statusMsg = "Konfiguration gespeichert und Dienste aktualisiert.";
    } catch (err) {
      this._statusMsg = `Speicherfehler: ${err.message || err}`;
    }
    this._render();
  }

  async _runTest() {
    if (!this._hass) return;
    const payload = {
      title: this._testPayload.title,
      message: this._testPayload.message,
      image: this._testPayload.image,
      action: this._testPayload.action,
      hide_action: this._testPayload.hide_action,
      critical: this._testPayload.critical,
      whatsapp_mode: this._testPayload.whatsapp_mode,
      actions: this._testPayload.actions,
    };
    if (this._testPayload.type.length > 0) {
      payload.type = this._testPayload.type;
    }
    if (this._testPayload.user.trim()) {
      payload.user = this._testPayload.user
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
    }
    if (this._testPayload.whatsapp_mode === "poll") {
      payload.poll_question = this._testPayload.poll_question || payload.message;
      payload.poll_options = this._testPayload.poll_options_text
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean);
    }
    try {
      this._testResult = await this._hass.callWS({
        type: "notification_engine_builder/test_notify",
        payload,
      });
      this._statusMsg = `Test ausgeführt (${this._testResult.dispatched.length} Aufrufe).`;
    } catch (err) {
      this._statusMsg = `Testfehler: ${err.message || err}`;
    }
    this._render();
  }

  async _importScript(scriptId, customName) {
    if (!this._hass || !scriptId) return;
    try {
      const res = await this._hass.callWS({
        type: "notification_engine_builder/import_script",
        script_entity_id: scriptId,
        service_name: customName || undefined,
      });
      if (res.profile) {
        this._config.custom_profiles = this._config.custom_profiles || [];
        this._config.custom_profiles.push(res.profile);
        await this._saveConfig();
        const warningCount = (res.profile.import_warnings || []).length;
        this._statusMsg = warningCount
          ? `Skript ${scriptId} importiert; ${warningCount} komplexe Struktur(en) wurden ausgelassen. Details stehen im Profil.`
          : `Skript ${scriptId} als Dienst '${res.profile.service_name}' importiert.`;
      }
    } catch (err) {
      this._statusMsg = `Importfehler: ${err.message || err}`;
    }
    this._render();
  }

  async _loadYamlExport() {
    if (!this._hass) return;
    try {
      const res = await this._hass.callWS({ type: "notification_engine_builder/export_yaml" });
      this._yamlExport = res.yaml || "";
    } catch (err) {
      this._statusMsg = `Exportfehler: ${err.message || err}`;
    }
    this._render();
  }

  _escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  _render() {
    this._rendered = true;
    const cfg = this._config;
    const tabs = [
      { id: "test", label: "Test & Actionable Builder" },
      { id: "contacts", label: "Kontakte & Gruppen" },
      { id: "channels", label: "Kanäle & Parameter" },
      { id: "profiles", label: "Aktions-Baukasten & Import" },
      { id: "export", label: "YAML-Skript Export" },
    ];

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          min-height: 100vh;
          background: var(--primary-background-color, #0f172a);
          color: var(--primary-text-color, #f1f5f9);
          font-family: var(--paper-font-body1_-_font-family, Roboto, system-ui, sans-serif);
          --m3-surface-1: var(--card-background-color, #1e293b);
          --m3-surface-2: color-mix(in srgb, var(--primary-color, #38bdf8) 8%, var(--m3-surface-1));
          --m3-accent: var(--primary-color, #38bdf8);
          --m3-radius-xl: 28px;
          --m3-radius-md: 18px;
        }
        .topbar {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          padding: 18px 24px;
          background: var(--m3-surface-2);
          border-bottom: 1px solid var(--divider-color, rgba(148,163,184,0.2));
        }
        .brand-title {
          display: flex;
          align-items: center;
          gap: 12px;
          font-size: 1.35rem;
          font-weight: 700;
          letter-spacing: -0.02em;
        }
        .pill-btn {
          border: none;
          border-radius: 9999px;
          padding: 10px 20px;
          font-weight: 600;
          cursor: pointer;
          background: var(--m3-accent);
          color: #fff;
          transition: transform 0.15s ease, opacity 0.15s ease;
        }
        .pill-btn:hover { opacity: 0.92; transform: translateY(-1px); }
        .pill-btn.tonal {
          background: color-mix(in srgb, var(--m3-accent) 18%, transparent);
          color: var(--primary-text-color);
        }
        .pill-btn.danger {
          background: #e11d48;
          color: #fff;
        }
        .tabs {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          padding: 14px 24px;
        }
        .tab-chip {
          border: 1px solid var(--divider-color, rgba(148,163,184,0.3));
          border-radius: 9999px;
          padding: 8px 16px;
          background: transparent;
          color: var(--primary-text-color);
          cursor: pointer;
          font-weight: 500;
        }
        .tab-chip.active {
          background: var(--m3-accent);
          border-color: var(--m3-accent);
          color: #fff;
        }
        .container {
          max-width: 1240px;
          margin: 0 auto;
          padding: 8px 24px 48px;
          display: grid;
          gap: 18px;
        }
        .card {
          background: var(--m3-surface-1);
          border-radius: var(--m3-radius-xl);
          padding: 22px;
          box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
          border: 1px solid var(--divider-color, rgba(148,163,184,0.16));
        }
        .grid-2 {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
          gap: 14px;
        }
        .grid-3 {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
          gap: 12px;
        }
        label {
          display: block;
          font-size: 0.82rem;
          opacity: 0.8;
          margin-bottom: 4px;
        }
        input, select, textarea {
          width: 100%;
          box-sizing: border-box;
          padding: 10px 14px;
          border-radius: var(--m3-radius-md);
          border: 1px solid var(--divider-color, rgba(148,163,184,0.3));
          background: var(--primary-background-color, #0f172a);
          color: var(--primary-text-color, #f1f5f9);
          font-family: inherit;
        }
        .status-banner {
          margin: 0 24px;
          padding: 12px 18px;
          border-radius: var(--m3-radius-md);
          background: color-mix(in srgb, var(--m3-accent) 20%, transparent);
          font-weight: 500;
        }
        pre {
          background: #020617;
          color: #e2e8f0;
          padding: 16px;
          border-radius: var(--m3-radius-md);
          overflow-x: auto;
          font-size: 0.85rem;
        }
      </style>

      <div class="topbar">
        <div class="brand-title">
          ${this._narrow ? `<ha-menu-button .hass=${this._hass} .narrow=${this._narrow}></ha-menu-button>` : ""}
          <span>Notification Engine Builder</span>
        </div>
        <button class="pill-btn" id="btn-save">Konfiguration speichern</button>
      </div>

      ${this._statusMsg ? `<div class="status-banner">${this._escapeHtml(this._statusMsg)}</div>` : ""}

      <div class="tabs">
        ${tabs
          .map(
            (t) =>
              `<button class="tab-chip ${this._activeTab === t.id ? "active" : ""}" data-tab="${t.id}">${t.label}</button>`
          )
          .join("")}
      </div>

      <div class="container">
        ${!cfg ? `<div class="card">Lade Konfiguration...</div>` : this._renderActiveTab(cfg)}
      </div>
    `;

    this._bindEvents();
  }

  _renderActiveTab(cfg) {
    if (this._activeTab === "test") {
      const p = this._testPayload;
      const channels = [
        "all",
        "mobile",
        "whatsapp",
        "telegram",
        "discord",
        "persistent",
        "alexa",
        "ntfy",
        "pushover",
      ];
      return `
        <div class="card">
          <h2>Live-Test & Actionable Notification Designer</h2>
          <p>Lasse Kanäle und Empfänger leer, um automatisch Admin-Fallback und Standardkanal zu testen.</p>
          <div class="grid-2">
            <div>
              <label>Titel (optional)</label>
              <input id="test-title" value="${this._escapeHtml(p.title)}" />
            </div>
            <div>
              <label>Empfänger / Gruppen (kommagetrennt, leer = Admin)</label>
              <input id="test-user" value="${this._escapeHtml(p.user)}" placeholder="sebi, home, kosti" />
            </div>
          </div>
          <div style="margin-top:12px">
            <label>Nachricht</label>
            <textarea id="test-message" rows="2">${this._escapeHtml(p.message)}</textarea>
          </div>
          <div class="grid-2" style="margin-top:12px">
            <div>
              <label>Bild-URL</label>
              <input id="test-image" value="${this._escapeHtml(p.image)}" placeholder="https://.../snapshot.jpg" />
            </div>
            <div>
              <label>Action-URL</label>
              <input id="test-action" value="${this._escapeHtml(p.action)}" placeholder="/lovelace/0" />
            </div>
          </div>
          <div style="margin-top:14px">
            <label>Kanäle (leer = implizite Auswahl / Fallback)</label>
            <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:6px">
              ${channels
                .map(
                  (c) => `
                  <button class="tab-chip ${p.type.includes(c) ? "active" : ""}" data-toggle-type="${c}">${c}</button>
                `
                )
                .join("")}
            </div>
          </div>

          <div class="grid-2" style="margin-top:14px">
            <div>
              <label>WhatsApp Modus</label>
              <select id="test-wa-mode">
                <option value="text" ${p.whatsapp_mode === "text" ? "selected" : ""}>Text / Bild automatisch</option>
                <option value="image" ${p.whatsapp_mode === "image" ? "selected" : ""}>Bild senden</option>
                <option value="poll" ${p.whatsapp_mode === "poll" ? "selected" : ""}>WhatsApp Umfrage (send_poll)</option>
              </select>
            </div>
            <div style="display:flex;align-items:center;gap:16px;padding-top:20px">
              <label style="display:flex;align-items:center;gap:6px">
                <input type="checkbox" id="test-critical" style="width:auto" ${p.critical ? "checked" : ""} /> Critical Alert
              </label>
              <label style="display:flex;align-items:center;gap:6px">
                <input type="checkbox" id="test-hide-action" style="width:auto" ${p.hide_action ? "checked" : ""} /> Hide Action
              </label>
            </div>
          </div>

          ${
            p.whatsapp_mode === "poll"
              ? `<div class="grid-2" style="margin-top:12px">
                  <div>
                    <label>Umfrage-Frage</label>
                    <input id="test-poll-q" value="${this._escapeHtml(p.poll_question)}" />
                  </div>
                  <div>
                    <label>Antwortoptionen (eine pro Zeile)</label>
                    <textarea id="test-poll-opts" rows="3">${this._escapeHtml(p.poll_options_text)}</textarea>
                  </div>
                </div>`
              : ""
          }

          <div style="margin-top:16px">
            <h3>Actionable Mobile Buttons (${p.actions.length})</h3>
            ${p.actions
              .map(
                (a, idx) => `
              <div class="grid-2" style="padding:10px;border-radius:14px;background:var(--m3-surface-2);margin-bottom:8px">
                <input data-act-idx="${idx}" data-act-key="title" value="${this._escapeHtml(a.title)}" placeholder="Button-Titel" />
                <input data-act-idx="${idx}" data-act-key="action" value="${this._escapeHtml(a.action)}" placeholder="URI oder EVENT_ID oder REPLY" />
                <input data-act-idx="${idx}" data-act-key="uri" value="${this._escapeHtml(a.uri || "")}" placeholder="URI (bei action=URI)" />
                <button class="pill-btn danger" data-del-act="${idx}">Button entfernen</button>
              </div>
            `
              )
              .join("")}
            <button class="pill-btn tonal" id="btn-add-action">+ Actionable Button hinzufügen</button>
          </div>

          <div style="margin-top:18px;display:flex;gap:12px">
            <button class="pill-btn" id="btn-run-test">Testbenachrichtigung senden</button>
          </div>
          ${this._testResult ? `<pre style="margin-top:14px">${this._escapeHtml(JSON.stringify(this._testResult, null, 2))}</pre>` : ""}
        </div>
      `;
    }

    if (this._activeTab === "contacts") {
      const entries = Object.entries(cfg.contacts || {});
      const groupEntries = Object.entries(cfg.groups || {});
      return `
        <div class="card">
          <h2>Kontakte & Telefonbuch</h2>
          ${entries
            .map(
              ([id, c]) => `
            <div class="grid-2" style="padding:12px;border-radius:16px;background:var(--m3-surface-2);margin-bottom:10px">
              <div><label>Benutzer-Key</label><input value="${this._escapeHtml(id)}" disabled /></div>
              <div><label>Mobile Notify Service</label><input data-contact="${id}" data-ckey="mobile_service" value="${this._escapeHtml(c.mobile_service || "")}" placeholder="notify.sebis_gerate" /></div>
              <div><label>WhatsApp Nummer oder @g.us</label><input data-contact="${id}" data-ckey="whatsapp" value="${this._escapeHtml(c.whatsapp || "")}" placeholder="123456789 oder ...@g.us" /></div>
              <div><label>Alexa Media Player</label><input data-contact="${id}" data-ckey="alexa_entity" value="${this._escapeHtml(c.alexa_entity || "")}" placeholder="media_player.echo_show" /></div>
              <div>
                <label style="display:flex;align-items:center;gap:6px;margin-top:18px">
                  <input type="checkbox" style="width:auto" data-contact-chk="${id}" ${c.whatsapp_only ? "checked" : ""} /> Implizit WhatsApp-Only
                </label>
              </div>
              <div style="display:flex;align-items:end">
                <button class="pill-btn danger" data-del-contact="${id}">Entfernen</button>
              </div>
            </div>
          `
            )
            .join("")}
          <div style="display:flex;gap:10px;margin-top:12px">
            <input id="new-contact-id" placeholder="Neuer Key (z.B. alfi oder wa_group_team)" style="max-width:300px" />
            <button class="pill-btn tonal" id="btn-add-contact">+ Kontakt hinzufügen</button>
          </div>
        </div>

        <div class="card">
          <h2>Gruppen (z.B. home, friends, all)</h2>
          ${groupEntries
            .map(
              ([gid, members]) => `
            <div class="grid-2" style="margin-bottom:10px">
              <input value="${this._escapeHtml(gid)}" disabled />
              <input data-group="${gid}" value="${this._escapeHtml((members || []).join(", "))}" placeholder="Mitglieder kommagetrennt" />
            </div>
          `
            )
            .join("")}
          <div style="display:flex;gap:10px;margin-top:12px">
            <input id="new-group-id" placeholder="Neue Gruppe (z.B. friends)" style="max-width:300px" />
            <button class="pill-btn tonal" id="btn-add-group">+ Gruppe hinzufügen</button>
          </div>
        </div>
      `;
    }

    if (this._activeTab === "channels") {
      const s = cfg.settings || {};
      return `
        <div class="card">
          <h2>Globale Defaults & Kanal-Konfiguration</h2>
          <div class="grid-2">
            <div>
              <label>Admin-Standardempfänger (Fallback)</label>
              <input id="set-admin" value="${this._escapeHtml(s.admin_user || "")}" />
            </div>
            <div>
              <label>Standardkanal</label>
              <input id="set-default-ch" value="${this._escapeHtml(s.default_channel || "mobile")}" />
            </div>
            <div>
              <label>WhatsApp Länderpräfix</label>
              <input id="set-wa-prefix" value="${this._escapeHtml(s.whatsapp_country_prefix || "491")}" />
            </div>
            <div>
              <label>Telegram Standard-Entity</label>
              <input id="ch-telegram-ent" value="${this._escapeHtml(cfg.channels.telegram?.entity_id || "")}" placeholder="notify.telegram_bot_..." />
            </div>
            <div>
              <label>Discord Service</label>
              <input id="ch-discord-srv" value="${this._escapeHtml(cfg.channels.discord?.service || "rest_command.discord_send_message")}" />
            </div>
            <div>
              <label>Ntfy Service</label>
              <input id="ch-ntfy-srv" value="${this._escapeHtml(cfg.channels.ntfy?.service || "notify.ntfy")}" />
            </div>
          </div>
        </div>
      `;
    }

    if (this._activeTab === "profiles") {
      const profiles = cfg.custom_profiles || [];
      return `
        <div class="card">
          <h2>Skript-Importer (für Einsteiger)</h2>
          <p>Importiere ein bestehendes Home-Assistant-Skript, übernimm seine Aktionen und passe Dienstnamen sowie Parameter an.</p>
          <div class="grid-2">
            <select id="import-script-select">
              <option value="">-- Skript auswählen --</option>
              ${this._scripts
                .map(
                  (sc) =>
                    `<option value="${this._escapeHtml(sc.entity_id)}">${this._escapeHtml(sc.name)} (${this._escapeHtml(sc.entity_id)})</option>`
                )
                .join("")}
            </select>
            <input id="import-service-name" placeholder="Neuer Dienstname (optional, z.B. alarm_klingel)" />
          </div>
          <button class="pill-btn tonal" id="btn-import-script" style="margin-top:12px">Skript importieren</button>
        </div>

        <div class="card">
          <h2>Benutzerdefinierte Benachrichtigungsdienste (${profiles.length})</h2>
          ${profiles
            .map(
              (prof, idx) => `
            <div style="padding:14px;border-radius:16px;background:var(--m3-surface-2);margin-bottom:12px">
              <div class="grid-2">
                <div>
                  <label>Dienstname (notification_engine_builder.&lt;name&gt;)</label>
                  <input data-prof-idx="${idx}" data-pkey="service_name" value="${this._escapeHtml(prof.service_name)}" />
                </div>
                <div>
                  <label>Anzeigename</label>
                  <input data-prof-idx="${idx}" data-pkey="friendly_name" value="${this._escapeHtml(prof.friendly_name)}" />
                </div>
              </div>
              <div style="margin-top:10px">
                ${(prof.import_warnings || []).length
                  ? `<div style="color:var(--warning-color);margin-bottom:10px"><strong>Importhinweise:</strong><ul>${prof.import_warnings
                      .map((warning) => `<li>${this._escapeHtml(warning)}</li>`)
                      .join("")}</ul></div>`
                  : ""}
                <strong>Aktionen (${(prof.steps || []).length})</strong>
                ${(prof.steps || [])
                  .map(
                    (st, sIdx) => `
                  <div class="grid-3" style="margin-top:8px;padding:10px;border-radius:12px;background:var(--m3-surface-1)">
                    <div>
                      <label>Aktion / Dienst</label>
                      <input list="ha-actions-list" data-step-prof="${idx}" data-step-idx="${sIdx}" data-skey="action" value="${this._escapeHtml(st.action)}" placeholder="domain.service" />
                    </div>
                    <div>
                      <label>Target (JSON, optional)</label>
                      <input data-step-prof="${idx}" data-step-idx="${sIdx}" data-skey="target_json" value="${this._escapeHtml(JSON.stringify(st.target || {}))}" placeholder='{"entity_id": "..."}' />
                    </div>
                    <div>
                      <label>Daten / Parameter (JSON)</label>
                      <input data-step-prof="${idx}" data-step-idx="${sIdx}" data-skey="data_json" value="${this._escapeHtml(JSON.stringify(st.data || {}))}" placeholder='{"message": "{{ message }}"}' />
                    </div>
                  </div>
                `
                  )
                  .join("")}
              </div>
              <div style="margin-top:10px;display:flex;gap:10px">
                <button class="pill-btn tonal" data-add-step="${idx}">+ Aktion hinzufügen</button>
                <button class="pill-btn danger" data-del-prof="${idx}">Profil löschen</button>
              </div>
            </div>
          `
            )
            .join("")}
          <button class="pill-btn" id="btn-new-profile">+ Neuen Dienst anlegen</button>
          <datalist id="ha-actions-list">
            ${this._availableActions.map((a) => `<option value="${this._escapeHtml(a)}"></option>`).join("")}
          </datalist>
        </div>
      `;
    }

    return `
      <div class="card">
        <h2>YAML-Skript Export (Notification-Engine kompatibel)</h2>
        <button class="pill-btn" id="btn-refresh-yaml">YAML jetzt generieren</button>
        <pre style="margin-top:14px">${this._escapeHtml(this._yamlExport || "Klicke auf 'YAML jetzt generieren'...")}</pre>
      </div>
    `;
  }

  _bindEvents() {
    const root = this.shadowRoot;
    root.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._activeTab = btn.dataset.tab;
        if (this._activeTab === "export" && !this._yamlExport) {
          this._loadYamlExport();
          return;
        }
        this._render();
      });
    });

    const saveBtn = root.querySelector("#btn-save");
    if (saveBtn) saveBtn.addEventListener("click", () => this._saveConfig());

    const bindVal = (sel, obj, key) => {
      const el = root.querySelector(sel);
      if (el) {
        el.addEventListener("input", (e) => {
          obj[key] = e.target.value;
        });
      }
    };
    bindVal("#test-title", this._testPayload, "title");
    bindVal("#test-user", this._testPayload, "user");
    bindVal("#test-message", this._testPayload, "message");
    bindVal("#test-image", this._testPayload, "image");
    bindVal("#test-action", this._testPayload, "action");
    bindVal("#test-poll-q", this._testPayload, "poll_question");
    bindVal("#test-poll-opts", this._testPayload, "poll_options_text");

    const waMode = root.querySelector("#test-wa-mode");
    if (waMode) {
      waMode.addEventListener("change", (e) => {
        this._testPayload.whatsapp_mode = e.target.value;
        this._render();
      });
    }
    const crit = root.querySelector("#test-critical");
    if (crit) {
      crit.addEventListener("change", (e) => {
        this._testPayload.critical = e.target.checked;
      });
    }
    const hideAct = root.querySelector("#test-hide-action");
    if (hideAct) {
      hideAct.addEventListener("change", (e) => {
        this._testPayload.hide_action = e.target.checked;
      });
    }

    root.querySelectorAll("[data-toggle-type]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const t = btn.dataset.toggleType;
        const arr = this._testPayload.type;
        this._testPayload.type = arr.includes(t) ? arr.filter((x) => x !== t) : [...arr, t];
        this._render();
      });
    });

    const addActBtn = root.querySelector("#btn-add-action");
    if (addActBtn) {
      addActBtn.addEventListener("click", () => {
        this._testPayload.actions.push({ action: "URI", title: "Öffnen", uri: "/lovelace/0" });
        this._render();
      });
    }
    root.querySelectorAll("[data-del-act]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._testPayload.actions.splice(Number(btn.dataset.delAct), 1);
        this._render();
      });
    });
    root.querySelectorAll("[data-act-idx]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        const idx = Number(inp.dataset.actIdx);
        this._testPayload.actions[idx][inp.dataset.actKey] = e.target.value;
      });
    });

    const runBtn = root.querySelector("#btn-run-test");
    if (runBtn) runBtn.addEventListener("click", () => this._runTest());

    root.querySelectorAll("[data-contact]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        this._config.contacts[inp.dataset.contact][inp.dataset.ckey] = e.target.value;
      });
    });
    root.querySelectorAll("[data-contact-chk]").forEach((chk) => {
      chk.addEventListener("change", (e) => {
        this._config.contacts[chk.dataset.contactChk].whatsapp_only = e.target.checked;
      });
    });
    root.querySelectorAll("[data-del-contact]").forEach((btn) => {
      btn.addEventListener("click", () => {
        delete this._config.contacts[btn.dataset.delContact];
        this._render();
      });
    });
    const addContactBtn = root.querySelector("#btn-add-contact");
    if (addContactBtn) {
      addContactBtn.addEventListener("click", () => {
        const key = (root.querySelector("#new-contact-id").value || "").trim().toLowerCase();
        if (key && !this._config.contacts[key]) {
          this._config.contacts[key] = {
            mobile_service: "",
            whatsapp: "",
            whatsapp_only: false,
            alexa_entity: "",
          };
          this._render();
        }
      });
    }
    root.querySelectorAll("[data-group]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        this._config.groups[inp.dataset.group] = e.target.value
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);
      });
    });
    const addGroupBtn = root.querySelector("#btn-add-group");
    if (addGroupBtn) {
      addGroupBtn.addEventListener("click", () => {
        const key = (root.querySelector("#new-group-id").value || "").trim().toLowerCase();
        if (key && !this._config.groups[key]) {
          this._config.groups[key] = [];
          this._render();
        }
      });
    }

    if (this._config) {
      bindVal("#set-admin", this._config.settings, "admin_user");
      bindVal("#set-default-ch", this._config.settings, "default_channel");
      bindVal("#set-wa-prefix", this._config.settings, "whatsapp_country_prefix");
      if (this._config.channels?.telegram) {
        bindVal("#ch-telegram-ent", this._config.channels.telegram, "entity_id");
      }
      if (this._config.channels?.discord) {
        bindVal("#ch-discord-srv", this._config.channels.discord, "service");
      }
      if (this._config.channels?.ntfy) {
        bindVal("#ch-ntfy-srv", this._config.channels.ntfy, "service");
      }
    }

    const impBtn = root.querySelector("#btn-import-script");
    if (impBtn) {
      impBtn.addEventListener("click", () => {
        const sc = root.querySelector("#import-script-select").value;
        const name = root.querySelector("#import-service-name").value;
        this._importScript(sc, name);
      });
    }
    const newProfBtn = root.querySelector("#btn-new-profile");
    if (newProfBtn) {
      newProfBtn.addEventListener("click", () => {
        const idx = (this._config.custom_profiles || []).length + 1;
        this._config.custom_profiles.push({
          id: `custom_profile_${idx}`,
          service_name: `custom_profile_${idx}`,
          friendly_name: `Eigenes Profil ${idx}`,
          steps: [
            {
              action: "persistent_notification.create",
              target: {},
              data: { title: "{{ title }}", message: "{{ message }}" },
              enabled: true,
            },
          ],
        });
        this._render();
      });
    }
    root.querySelectorAll("[data-prof-idx]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        this._config.custom_profiles[Number(inp.dataset.profIdx)][inp.dataset.pkey] = e.target.value;
      });
    });
    root.querySelectorAll("[data-del-prof]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._config.custom_profiles.splice(Number(btn.dataset.delProf), 1);
        this._render();
      });
    });
    root.querySelectorAll("[data-add-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const prof = this._config.custom_profiles[Number(btn.dataset.addStep)];
        prof.steps.push({
          action: "notify.notify",
          target: {},
          data: { message: "{{ message }}" },
          enabled: true,
        });
        this._render();
      });
    });
    root.querySelectorAll("[data-step-prof]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        const prof = this._config.custom_profiles[Number(inp.dataset.stepProf)];
        const st = prof.steps[Number(inp.dataset.stepIdx)];
        if (inp.dataset.skey === "action") {
          st.action = e.target.value;
        } else if (inp.dataset.skey === "target_json") {
          try {
            st.target = JSON.parse(e.target.value);
          } catch {
            // Ignore incomplete JSON while typing
          }
        } else {
          try {
            st.data = JSON.parse(e.target.value);
          } catch {
            // Ignore incomplete JSON while typing
          }
        }
      });
    });

    const yamlBtn = root.querySelector("#btn-refresh-yaml");
    if (yamlBtn) yamlBtn.addEventListener("click", () => this._loadYamlExport());
  }
}

if (!customElements.get("notification-engine-panel")) {
  customElements.define("notification-engine-panel", NotificationEnginePanel);
}
