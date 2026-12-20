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
    this._serviceDescriptions = {};
    this._notifyServices = [];
    this._persons = [];
    this._entities = [];
    this._areas = [];
    this._devices = [];
    this._statusMsg = "";
    this._yamlExport = "";
    this._testResult = null;
    this._testPayload = {
      title: "Systemmeldung",
      message: "Testbenachrichtigung aus dem Builder",
      type: [],
      user: [],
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
    this._dirty = false;
    this._nativeEditors = new Map();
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
      let serviceDescriptions = {};
      try {
        serviceDescriptions = await this._hass.callWS({ type: "get_services" });
      } catch {
        // The editor can still use the live service-name list if descriptions are unavailable.
      }
      this._config = res.config;
      this._dirty = false;
      this._scripts = res.scripts || [];
      this._availableActions = res.available_actions || [];
      this._serviceDescriptions = serviceDescriptions || {};
      this._notifyServices = res.notify_services || [];
      this._discoveredChannels = res.discovered_channels || [];
      this._whatsappAccounts = res.whatsapp_accounts || [];
      this._persons = res.persons || [];
      this._areas = res.areas || [];
      this._devices = res.devices || [];
      this._entities = res.entities || Object.values(this._hass.states || {}).map((state) => ({
        entity_id: state.entity_id,
        name: state.attributes?.friendly_name || state.entity_id,
        domain: state.entity_id?.split(".")[0],
      }));
    } catch (err) {
      this._statusMsg = `Fehler beim Laden: ${err.message || err}`;
    } finally {
      this._loading = false;
      this._render();
      this._primeNativeEditor();
    }
  }

  async _primeNativeEditor() {
    if (customElements.get("ha-service-control") || typeof window.loadCardHelpers !== "function") return;
    try {
      const helpers = await window.loadCardHelpers();
      // Loading a native Lovelace editor also loads the shared service-control
      // and YAML editor chunks on supported HA frontend versions.
      helpers.createCardElement({ type: "picture", image: "/local/notification-engine-builder-placeholder.png" });
      await customElements.whenDefined("ha-service-control");
      if (this._rendered) this._render();
    } catch { /* YAML/custom editor fallback remains fully usable. */ }
  }

  async _saveConfig() {
    if (!this._hass || !this._config) return;
    try {
      const res = await this._hass.callWS({
        type: "notification_engine_builder/save_config",
        config: this._config,
      });
      this._config = res.config;
      this._dirty = false;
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
    if (this._testPayload.user.length) {
      payload.user = [...this._testPayload.user];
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
          ? `Skript ${scriptId} importiert; ${warningCount} komplexe Struktur(en) bleiben im YAML-Entwurf erhalten.`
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

  _personLabel(entityId) {
    const person = this._persons.find((item) => item.entity_id === entityId);
    return person ? `${person.name} (${person.entity_id})` : entityId;
  }

  _contactOptions(selected = "", includeGroups = false) {
    const contacts = Object.entries(this._config?.contacts || {});
    const groups = Object.entries(this._config?.groups || {});
    const values = [
      ...contacts.map(([id, contact]) => ({
        value: id,
        label: contact.whatsapp_group_jid
          ? `${contact.display_name || "WhatsApp-Gruppe"} (${contact.whatsapp_group_jid})`
          : contact.display_name || (contact.person_entity && this._personLabel(contact.person_entity)) || id,
      })),
      ...(includeGroups ? groups.map(([id]) => ({ value: id, label: `Gruppe: ${id}` })) : []),
    ];
    for (const person of this._persons) {
      if (!values.some((item) => item.value === person.entity_id)) {
        values.push({ value: person.entity_id, label: `${person.name} (${person.entity_id})` });
      }
    }
    const selectedValues = Array.isArray(selected) ? selected : selected ? [selected] : [];
    for (const value of selectedValues) {
      if (!values.some((item) => item.value === value)) {
        values.unshift({ value, label: `Nicht mehr vorhanden: ${value}`, disabled: true });
      }
    }
    return values;
  }

  _entityOptions(domain = [], selected = []) {
    const domains = Array.isArray(domain) ? domain : domain ? [domain] : [];
    const selectedValues = Array.isArray(selected) ? selected : selected ? [selected] : [];
    const options = this._entities
      .filter((item) => !domains.length || domains.includes(item.domain))
      .map((item) => ({
        value: item.entity_id,
        label: `${item.name} (${item.entity_id})`,
      }));
    for (const entityId of selectedValues) {
      if (entityId && !options.some((item) => item.value === entityId)) {
        options.push({ value: entityId, label: `Nicht verfügbar: ${entityId}`, disabled: true });
      }
    }
    return options.sort((a, b) => a.label.localeCompare(b.label, "de"));
  }

  _panelOptions() {
    const panels = this._hass?.panels || {};
    return Object.entries(panels).map(([key, panel]) => ({
      value: `/${panel.url_path || key}`,
      label: `${panel.title || key} (/${panel.url_path || key})`,
    }));
  }

  _cameraOptions() {
    return this._entities
      .filter((item) => item.domain === "camera")
      .map((item) => {
        const state = this._hass?.states?.[item.entity_id];
        const image = state?.attributes?.entity_picture || `/api/camera_proxy/${item.entity_id}`;
        return { value: image, label: `${item.name} (${item.entity_id})` };
      });
  }

  _selectOptions(options, selected = "", attrs = "") {
    const selectedValues = Array.isArray(selected) ? selected : [selected];
    const normalized = options.map((option) =>
      typeof option === "string" ? { value: option, label: option } : option
    );
    for (const value of selectedValues) {
      if (value !== "" && !normalized.some((option) => option.value === value)) {
        normalized.unshift({ value, label: `Aktuell: ${value}`, disabled: true });
      }
    }
    return normalized
      .map((option) => {
        const value = option.value;
        const label = option.label;
        const disabled = option.disabled ? " disabled" : "";
        const isSelected = selectedValues.includes(value) ? " selected" : "";
        return `<option value="${this._escapeHtml(value)}"${isSelected}${disabled}>${this._escapeHtml(label)}</option>`;
      })
      .join("");
  }

  _serviceDescriptor(actionName) {
    const [domain, service] = String(actionName || "").split(".", 2);
    const services = this._serviceDescriptions?.[domain];
    if (Array.isArray(services)) {
      return services.find((item) => (item.service || item.name) === service) || {};
    }
    return services?.[service] || {};
  }

  _renderServiceField(profileIdx, stepIdx, key, field, value) {
    const fieldName = field?.name || key.replace(/_/g, " ");
    const selector = field?.selector || {};
    const selectedValue = value ?? field?.default ?? "";
    const dataAttrs = `data-step-prof="${profileIdx}" data-step-idx="${stepIdx}" data-field-key="${this._escapeHtml(key)}"`;
    const objectSchema = selector.object?.fields || {};
    const objectValue = selectedValue && typeof selectedValue === "object" && !Array.isArray(selectedValue);
    if (selector.object || objectValue) {
      const currentFields = objectValue ? selectedValue : {};
      const childKeys = [...new Set([...Object.keys(objectSchema), ...Object.keys(currentFields)])];
      const childOptions = Object.keys(objectSchema).filter((childKey) => !(childKey in currentFields));
      const childControls = childKeys.map((childKey) => {
        const childField = objectSchema[childKey] || {};
        const childSelector = childField.selector || {};
        const childValue = currentFields[childKey] ?? childField.default ?? "";
        const childAttrs = `${dataAttrs} data-field-child="${this._escapeHtml(childKey)}"`;
        let control;
        if (childSelector.select?.options) {
          const options = childSelector.select.options.map((item) => typeof item === "object" ? item : { value: item, label: item });
          control = `<select ${childAttrs} ${childSelector.select.multiple ? "multiple" : ""}>${this._selectOptions(options, childValue)}</select>`;
        } else if (childSelector.entity) {
          const domains = childSelector.entity.filter?.map((filter) => filter.domain).filter(Boolean) || [];
          control = `<select ${childAttrs} ${childSelector.entity.multiple ? "multiple" : ""}>${this._selectOptions(this._entityOptions(domains, childValue), childValue)}</select>`;
        } else if (childSelector.boolean) {
          control = `<label><input type="checkbox" style="width:auto" ${childAttrs} ${childValue ? "checked" : ""} /> ${this._escapeHtml(childField.name || childKey)}</label>`;
        } else if (childSelector.number) {
          const number = childSelector.number;
          control = `<input type="number" ${childAttrs} value="${this._escapeHtml(childValue)}" ${number.min !== undefined ? `min="${number.min}"` : ""} ${number.max !== undefined ? `max="${number.max}"` : ""} ${number.step !== undefined ? `step="${number.step}"` : ""} />`;
        } else if (childValue && typeof childValue === "object") {
          control = `<span class="helper-text">Verschachtelter Parameter bleibt erhalten.</span>`;
        } else {
          control = `<input ${childAttrs} value="${this._escapeHtml(childValue)}" placeholder="${this._escapeHtml(childField.example || "Wert")}" />`;
        }
        return `<div><label>${this._escapeHtml(childField.name || childKey)}</label><div style="display:flex;gap:6px;align-items:center">${control}<button class="pill-btn danger" data-remove-object-child="${profileIdx}" data-step-idx="${stepIdx}" data-object-key="${this._escapeHtml(key)}" data-child-key="${this._escapeHtml(childKey)}" aria-label="Parameter entfernen">×</button></div></div>`;
      }).join("");
      const addControl = childOptions.length
        ? `<div style="display:flex;gap:6px;align-items:end"><select data-add-object-key="${this._escapeHtml(key)}" data-step-prof="${profileIdx}" data-step-idx="${stepIdx}">${this._selectOptions(childOptions.map((childKey) => ({ value: childKey, label: objectSchema[childKey]?.name || childKey })))}</select><button class="pill-btn tonal" data-add-object-child="${profileIdx}" data-step-idx="${stepIdx}" data-object-key="${this._escapeHtml(key)}">Parameter hinzufügen</button></div>`
        : "";
      return `<div><label>${this._escapeHtml(fieldName)}</label>${childKeys.length ? `<div class="grid-2">${childControls}</div>` : `<p class="helper-text">Keine Unterparameter beschrieben.</p>`}${addControl}</div>`;
    }
    if (selector.select?.options) {
      const options = selector.select.options.map((item) =>
        typeof item === "object" ? item : { value: item, label: item }
      );
      return `<div><label>${this._escapeHtml(fieldName)}</label><select ${dataAttrs} ${selector.select.multiple ? "multiple" : ""}>${this._selectOptions(options, selectedValue)}</select></div>`;
    }
    if (selector.entity) {
      const entity = selector.entity;
      const filters = entity.filter || [];
      const domains = [
        ...(entity.domain ? [entity.domain] : []),
        ...(Array.isArray(filters) ? filters.map((filter) => filter.domain).filter(Boolean) : []),
      ];
      const options = this._entityOptions(domains, selectedValue);
      return `<div><label>${this._escapeHtml(fieldName)}</label><select ${dataAttrs} ${entity.multiple ? "multiple" : ""}>${this._selectOptions(options, selectedValue)}</select></div>`;
    }
    if (selector.device) {
      const options = this._devices.map((device) => ({ value: device.id, label: device.name }));
      return `<div><label>${this._escapeHtml(fieldName)}</label><select ${dataAttrs} ${selector.device.multiple ? "multiple" : ""}>${this._selectOptions(options, selectedValue)}</select></div>`;
    }
    if (selector.area) {
      const options = this._areas.map((area) => ({ value: area.area_id, label: area.name }));
      return `<div><label>${this._escapeHtml(fieldName)}</label><select ${dataAttrs} ${selector.area.multiple ? "multiple" : ""}>${this._selectOptions(options, selectedValue)}</select></div>`;
    }
    if (selector.target) {
      const target = selectedValue && typeof selectedValue === "object" ? selectedValue : {};
      const targetConfig = selector.target;
      const controls = [];
      for (const key of ["entity", "area", "device"]) {
        if (!targetConfig[key]) continue;
        const dataKey = { entity: "entity_id", area: "area_id", device: "device_id" }[key];
        const options = key === "entity"
          ? this._entityOptions([], target[dataKey] || [])
          : key === "area"
            ? this._areas.map((area) => ({ value: area.area_id, label: area.name }))
            : this._devices.map((device) => ({ value: device.id, label: device.name }));
        controls.push(`<div><label>${key === "entity" ? "Entitäten" : key === "area" ? "Bereiche" : "Geräte"}</label><select multiple ${dataAttrs} data-field-target-key="${dataKey}">${this._selectOptions(options, target[dataKey] || [])}</select></div>`);
      }
      return controls.length ? `<div class="grid-3">${controls.join("")}</div>` : `<div class="helper-text">Kein auswählbares Ziel für diesen Parameter.</div>`;
    }
    if (selector.boolean) {
      return `<label><input type="checkbox" style="width:auto" ${dataAttrs} ${selectedValue ? "checked" : ""} /> ${this._escapeHtml(fieldName)}</label>`;
    }
    if (selector.number) {
      const number = selector.number;
      return `<div><label>${this._escapeHtml(fieldName)}</label><input type="number" ${dataAttrs} value="${this._escapeHtml(selectedValue)}" ${number.min !== undefined ? `min="${number.min}"` : ""} ${number.max !== undefined ? `max="${number.max}"` : ""} ${number.step !== undefined ? `step="${number.step}"` : ""} /></div>`;
    }
    if (selector.time || selector.date || selector.datetime) {
      const inputType = selector.datetime ? "datetime-local" : selector.date ? "date" : "time";
      return `<div><label>${this._escapeHtml(fieldName)}</label><input type="${inputType}" ${dataAttrs} value="${this._escapeHtml(selectedValue)}" /></div>`;
    }
    const placeholder = field?.example !== undefined ? `placeholder="${this._escapeHtml(field.example)}"` : "";
    const textSelector = selector.text || {};
    if (textSelector.multiline) {
      return `<div><label>${this._escapeHtml(fieldName)}</label><textarea ${dataAttrs} rows="2" ${placeholder}>${this._escapeHtml(selectedValue)}</textarea></div>`;
    }
    const inputType = ["url", "email", "password"].includes(textSelector.type) ? textSelector.type : "text";
    return `<div><label>${this._escapeHtml(fieldName)}</label><input type="${inputType}" ${dataAttrs} value="${this._escapeHtml(selectedValue)}" ${placeholder} /></div>`;
  }

  _renderStepEditor(step, profileIdx, stepIdx) {
    const descriptor = this._serviceDescriptor(step.action);
    const rawFields = descriptor.fields || {};
    const fields = {};
    for (const [fieldKey, field] of Object.entries(rawFields)) {
      if (field?.fields && typeof field.fields === "object") {
        Object.assign(fields, field.fields);
      } else {
        fields[fieldKey] = field;
      }
    }
    const data = step.data || {};
    const keys = [...new Set([...Object.keys(fields), ...Object.keys(data)])];
    const targetConfig = descriptor.target || {};
    const entityConfig = targetConfig.entity || {};
    const entityFilters = entityConfig.filter || [];
    const targetDomains = [
      ...(entityConfig.domain ? [entityConfig.domain] : []),
      ...(Array.isArray(entityConfig) ? entityConfig.flatMap((item) => typeof item === "string" ? [item] : item?.domain || []) : []),
      ...(Array.isArray(entityFilters) ? entityFilters.map((filter) => filter.domain).filter(Boolean) : []),
      ...(entityFilters && !Array.isArray(entityFilters) && entityFilters.domain ? [entityFilters.domain] : []),
    ];
    const selectedEntities = step.target?.entity_id || [];
    const currentDomain = String(step.action || "").split(".")[0];
    const currentService = String(step.action || "").split(".").slice(1).join(".");
    const domains = [...new Set(this._availableActions.map((action) => action.split(".")[0]))];
    if (currentDomain && !domains.includes(currentDomain)) domains.unshift(currentDomain);
    const serviceNames = this._availableActions
      .filter((action) => action.startsWith(`${currentDomain}.`))
      .map((action) => action.slice(currentDomain.length + 1));
    if (currentService && !serviceNames.includes(currentService)) serviceNames.unshift(currentService);
    const serviceOptions = serviceNames.map((service) => {
      const description = this._serviceDescriptor(`${currentDomain}.${service}`);
      return {
        value: service,
        label: description.name ? `${description.name} (${service})` : service,
        disabled: !this._availableActions.includes(`${currentDomain}.${service}`),
      };
    });
    const targetControls = [];
    if (targetConfig.entity || step.target?.entity_id) {
      targetControls.push(`<div><label>Ziel-Entitäten</label><select multiple data-step-prof="${profileIdx}" data-step-idx="${stepIdx}" data-target-key="entity_id">${this._selectOptions(this._entityOptions(targetDomains, selectedEntities), selectedEntities)}</select></div>`);
    }
    if (targetConfig.area || step.target?.area_id) {
      const selectedAreas = step.target?.area_id || [];
      const options = this._areas.map((area) => ({ value: area.area_id, label: area.name }));
      targetControls.push(`<div><label>Zielbereiche</label><select multiple data-step-prof="${profileIdx}" data-step-idx="${stepIdx}" data-target-key="area_id">${this._selectOptions(options, selectedAreas)}</select></div>`);
    }
    if (targetConfig.device || step.target?.device_id) {
      const selectedDevices = step.target?.device_id || [];
      const options = this._devices.map((device) => ({ value: device.id, label: device.name }));
      targetControls.push(`<div><label>Zielgeräte</label><select multiple data-step-prof="${profileIdx}" data-step-idx="${stepIdx}" data-target-key="device_id">${this._selectOptions(options, selectedDevices)}</select></div>`);
    }
    if (!targetControls.length && Object.keys(step.target || {}).length) {
      targetControls.push(`<div><label>Ziel-Entitäten</label><select multiple data-step-prof="${profileIdx}" data-step-idx="${stepIdx}" data-target-key="entity_id">${this._selectOptions(this._entityOptions([], selectedEntities), selectedEntities)}</select></div>`);
    }
    const targetControl = targetControls.length
      ? `<div class="grid-3" style="margin-top:10px">${targetControls.join("")}</div>`
      : "";
    return `
      <div style="margin-top:10px;padding:12px;border-radius:12px;background:var(--m3-surface-1)">
        <div data-native-action-editor="${profileIdx}:${stepIdx}" style="margin-bottom:10px"></div>
        <div class="grid-2">
          <div><label>Dienstbereich</label><select data-step-prof="${profileIdx}" data-step-idx="${stepIdx}" data-skey="action-domain"><option value="">Bereich auswählen</option>${this._selectOptions(domains, currentDomain)}</select></div>
          <div><label>Aktion</label><select data-step-prof="${profileIdx}" data-step-idx="${stepIdx}" data-skey="action-service"><option value="">Aktion auswählen</option>${this._selectOptions(serviceOptions, currentService)}</select></div>
          ${targetControl}
        </div>
        ${keys.length ? `<div class="grid-3" style="margin-top:10px">${keys.map((key) => this._renderServiceField(profileIdx, stepIdx, key, fields[key] || {}, data[key])).join("")}</div>` : `<p class="helper-text">Dieser Dienst hat keine beschriebenen Parameter.</p>`}
        <div style="display:flex;justify-content:flex-end;margin-top:8px"><button class="pill-btn danger" data-del-step="${profileIdx}" data-step-idx="${stepIdx}">Aktion entfernen</button></div>
      </div>`;
  }

  _render() {
    this._rendered = true;
    const cfg = this._config;
    const tabs = [
      { id: "overview", label: "Übersicht" },
      { id: "test", label: "Nachricht senden" },
      { id: "contacts", label: "Kontakte & Gruppen" },
      { id: "profiles", label: "Aktions-Baukasten" },
      { id: "channels", label: "Benachrichtigungsdienste" },
      { id: "settings", label: "Einstellungen" },
      { id: "diagnostics", label: "Diagnose" },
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
        .pill-btn.dirty { box-shadow: 0 0 0 3px color-mix(in srgb, var(--m3-accent) 28%, transparent); }
        .status-row { display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid var(--divider-color, rgba(148,163,184,.18)); }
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
        @media (max-width: 700px) { .topbar { padding:14px; } .tabs { padding:10px 14px; overflow-x:auto; flex-wrap:nowrap; } .tab-chip { white-space:nowrap; } .container { padding:8px 14px 36px; } .card { padding:16px; border-radius:20px; } }
        @media (prefers-reduced-motion: reduce) { * { transition:none !important; scroll-behavior:auto !important; } }
        .seb-footer { max-width:1240px; margin:0 auto; padding:18px 24px 24px; text-align:center; font-size:.8rem; line-height:1.6; color:var(--secondary-text-color); }
        .seb-footer-actions, .seb-footer-attribution { display:flex; flex-wrap:wrap; justify-content:center; gap:8px 12px; }
        .seb-footer-attribution { margin-top:10px; }
        .seb-footer a { color:inherit; text-decoration:none; }
        .seb-footer a:hover, .seb-footer a:focus-visible { text-decoration:underline; }
        .seb-footer .seb-footer-button { display:inline-flex; align-items:center; justify-content:center; min-height:36px; padding:6px 12px; border:1px solid currentColor; border-radius:999px; }
        @media (max-width:700px) { .seb-footer { padding:16px 14px 20px; } .seb-footer-actions, .seb-footer-attribution { flex-direction:column; align-items:stretch; } }
      </style>

      <div class="topbar">
        <div class="brand-title">
          ${this._narrow ? `<ha-menu-button .hass=${this._hass} .narrow=${this._narrow}></ha-menu-button>` : ""}
          <span>Notification Engine Builder</span>
        </div>
        <button class="pill-btn ${this._dirty ? "dirty" : ""}" id="btn-save">${this._dirty ? "Änderungen speichern" : "Gespeichert"}</button>
      </div>

      ${this._dirty ? `<div class="status-banner">Ungespeicherte Änderungen · Speichern, bevor du den Bereich verlässt.</div>` : ""}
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
      <footer class="seb-footer" aria-label="Application information">
        <div class="seb-footer-actions">
          <a class="seb-footer-button" href="https://github.com/seb5594/Home-Assistant-Hub" target="_blank" rel="noopener noreferrer">Take a look at my other Home Assistant Projects!</a>
          <a class="seb-footer-button" href="https://PayPal.me/seb5594" target="_blank" rel="noopener noreferrer">☕ Support my work 🍺</a>
        </div>
        <div class="seb-footer-attribution">
          <a href="https://github.com/seb5594/hass-notification_engine_builder-integration" target="_blank" rel="noopener noreferrer">Application developed by seb5594 (Sebastian Schmidt)</a>
          <a href="https://github.com/seb5594" target="_blank" rel="noopener noreferrer">Made with ❤️‍🔥 in Germany 🇩🇪</a>
        </div>
      </footer>
    `;

    this._bindEvents();
  }

  _renderActiveTab(cfg) {
    if (this._activeTab === "overview") {
      const channels = cfg.channels || {};
      const discovered = this._discoveredChannels || [];
      return `<div class="card"><h2>Notification Engine</h2><p>Persönliche Routing-Regeln, WhatsApp-Telefonbuch und HA-Aktionsprofile an einem Ort.</p>
        <div class="grid-3"><div><strong>${Object.keys(cfg.contacts || {}).length}</strong><br><span class="helper-text">Kontakte</span></div><div><strong>${Object.keys(cfg.groups || {}).length}</strong><br><span class="helper-text">Gruppen</span></div><div><strong>${Object.keys(channels).filter((key) => channels[key]?.enabled !== false).length}</strong><br><span class="helper-text">Aktive Dienste</span></div></div>
        <h3>Erkannte Dienste</h3>${discovered.map((item) => `<div class="status-row"><span>${item.status === "ready" ? "●" : "○"} ${this._escapeHtml(item.id)}</span><span>${item.available ? "Bereit" : "Nicht erkannt"}</span></div>`).join("") || "<p>Diensterkennung wird geladen …</p>"}</div>`;
    }
    if (this._activeTab === "settings") {
      this._activeTab = "channels";
      return this._renderActiveTab(cfg);
    }
    if (this._activeTab === "diagnostics") {
      return `<div class="card"><h2>Diagnose</h2><p>Jeder Versand wird als angenommen, mit Nachrichten-ID oder als Fehler ausgewiesen. Eine erfolgreiche HA-Aktion ist keine Zustellbestätigung.</p>${this._testResult ? `<pre>${this._escapeHtml(JSON.stringify(this._testResult, null, 2))}</pre>` : "<p>Noch kein Testversand ausgeführt.</p>"}</div>`;
    }
    if (this._activeTab === "test") {
      const p = this._testPayload;
      const channels = [
        { value: "all", label: "Alle" },
        { value: "mobile", label: "Mobile App" },
        { value: "whatsapp", label: "WhatsApp" },
        { value: "telegram", label: "Telegram" },
        { value: "discord", label: "Discord" },
        { value: "persistent", label: "Persistent" },
        { value: "alexa", label: "Alexa TTS" },
        { value: "ntfy", label: "Ntfy" },
        { value: "pushover", label: "Pushover" },
        { value: "gotify", label: "Gotify" },
        { value: "signal", label: "Signal" },
      ];
      const users = this._contactOptions(p.user, true);
      const imageOptions = this._cameraOptions();
      const panelOptions = this._panelOptions();
      return `
        <div class="card">
          <h2>Live-Test & Actionable Notification Designer</h2>
          <p>Leer gelassene Empfänger und Kanäle verwenden die gewählte Fallback-Person und den Standardkanal.</p>
          <div class="grid-2">
            <div>
              <label>Titel (optional, Vorschläge anklicken)</label>
              <input id="test-title" list="title-options" value="${this._escapeHtml(p.title)}" />
              <datalist id="title-options"><option value="Systemmeldung"></option><option value="Türklingel"></option><option value="Sicherheitsmeldung"></option><option value="Haushaltsmeldung"></option></datalist>
            </div>
            <div>
              <label>Personen und Gruppen (leer = Fallback)</label>
              <select id="test-user" multiple size="4">${this._selectOptions(users, p.user)}</select>
            </div>
          </div>
          <div style="margin-top:12px">
            <label>Nachricht</label>
            <textarea id="test-message" rows="2">${this._escapeHtml(p.message)}</textarea>
          </div>
          <div class="grid-2" style="margin-top:12px">
            <div>
              <label>Kamera auswählen (optional)</label>
              <select id="test-camera"><option value="">Keine Kamera</option>${this._selectOptions(imageOptions, p.image)}</select>
              <label style="margin-top:8px">Bild-URL (für externe Bilder)</label>
              <input id="test-image" list="image-options" value="${this._escapeHtml(p.image)}" placeholder="https://…/snapshot.jpg" />
              <datalist id="image-options">${imageOptions.map((item) => `<option value="${this._escapeHtml(item.value)}">${this._escapeHtml(item.label)}</option>`).join("")}</datalist>
            </div>
            <div>
              <label>Action-Ziel (Home-Assistant-Seite auswählen)</label>
              <input id="test-action" list="action-options" value="${this._escapeHtml(p.action)}" placeholder="/lovelace/0" />
              <datalist id="action-options">${panelOptions.map((item) => `<option value="${this._escapeHtml(item.value)}">${this._escapeHtml(item.label)}</option>`).join("")}</datalist>
            </div>
          </div>
          <div style="margin-top:14px">
            <label>Kanäle (leer = implizite Auswahl / Fallback)</label>
            <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:6px">
              ${channels
                .map(
                  (c) => `
                  <button class="tab-chip ${p.type.includes(c.value) ? "active" : ""}" data-toggle-type="${c.value}">${c.label}</button>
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
              <div class="grid-3" style="padding:10px;border-radius:14px;background:var(--m3-surface-2);margin-bottom:8px">
                <select data-act-idx="${idx}" data-act-key="title">${this._selectOptions(["Öffnen", "Antworten", "Tür öffnen", "Bestätigen", "Ignorieren"], a.title)}</select>
                <select data-act-idx="${idx}" data-act-key="action">${this._selectOptions(["URI", "REPLY", "OPEN_DOOR"], a.action)}</select>
                <input data-act-idx="${idx}" data-act-key="uri" list="action-options" value="${this._escapeHtml(a.uri || "")}" placeholder="URI (bei URI-Aktion)" />
                <select data-act-idx="${idx}" data-act-key="behavior">${this._selectOptions([{ value: "default", label: "Normale Aktion" }, { value: "textInput", label: "Antwortfeld öffnen" }], a.behavior || "default")}</select>
                <select data-act-idx="${idx}" data-act-key="activationMode">${this._selectOptions([{ value: "foreground", label: "App im Vordergrund" }, { value: "background", label: "Im Hintergrund" }], a.activationMode || "foreground")}</select>
                <select data-act-idx="${idx}" data-act-key="textInputButtonTitle">${this._selectOptions(["Senden", "Antworten", "OK"], a.textInputButtonTitle || "Senden")}</select>
                <select data-act-idx="${idx}" data-act-key="textInputPlaceholder">${this._selectOptions(["Nachricht eingeben", "Antwort eingeben", "Text eingeben"], a.textInputPlaceholder || "Nachricht eingeben")}</select>
                <label style="display:flex;align-items:center;gap:6px"><input type="checkbox" style="width:auto" data-act-idx="${idx}" data-act-key="destructive" ${a.destructive ? "checked" : ""} /> Destruktiv</label>
                <label style="display:flex;align-items:center;gap:6px"><input type="checkbox" style="width:auto" data-act-idx="${idx}" data-act-key="authenticationRequired" ${a.authenticationRequired ? "checked" : ""} /> Authentifizierung nötig</label>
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
      const personOptions = this._persons.map((person) => ({
        value: person.entity_id,
        label: `${person.name} (${person.entity_id})`,
      }));
      const linkedPersons = new Set(entries.map(([, contact]) => contact.person_entity).filter(Boolean));
      const unlinkedPersons = personOptions.filter(
        (person) => !linkedPersons.has(person.value) && !cfg.contacts[person.value]
      );
      const notifyOptions = ["mobile", "whatsapp", "telegram", "alexa", "discord", "ntfy", "gotify", "pushover", "signal", "persistent", ...this._notifyServices];
      const mediaPlayers = this._entityOptions("media_player");
      return `
        <div class="card">
          <h2>Personen und WhatsApp-Telefonbuch</h2>
          <p>Jede Telefonnummer gehört genau einer Home-Assistant-Person. WhatsApp-Gruppen werden als separate Ziele geführt.</p>
          ${entries
            .map(
              ([id, c]) => {
                const numbers = Array.isArray(c.whatsapp_numbers) && c.whatsapp_numbers.length
                  ? c.whatsapp_numbers
                  : c.whatsapp ? [c.whatsapp] : [];
                const personOptionsForContact = [...personOptions];
                if (c.person_entity && !personOptionsForContact.some((option) => option.value === c.person_entity)) {
                  personOptionsForContact.unshift({ value: c.person_entity, label: `Nicht verfügbar: ${c.person_entity}`, disabled: true });
                }
                return `
            <div class="grid-2" style="padding:12px;border-radius:16px;background:var(--m3-surface-2);margin-bottom:10px">
              <div><label>Anzeigename (stabile ID: ${this._escapeHtml(id)})</label><input data-contact="${id}" data-ckey="display_name" value="${this._escapeHtml(c.display_name || id)}" /></div>
              ${c.whatsapp_group_jid !== undefined ? `<div><label>WhatsApp-Gruppenadresse (JID)</label><input type="text" inputmode="numeric" data-wa-group="${id}" value="${this._escapeHtml(c.whatsapp_group_jid || "")}" placeholder="120363000000000000@g.us" /></div>` : `<div><label>Zugeordnete Person</label><select data-contact="${id}" data-ckey="person_entity"><option value="">Person auswählen</option>${this._selectOptions(personOptionsForContact, c.person_entity || "")}</select></div>`}
              <div><label>Mobile App Service</label><select data-contact="${id}" data-ckey="mobile_service"><option value="">Standarddienst verwenden</option>${this._selectOptions(notifyOptions, c.mobile_service || "")}</select></div>
              <div><label>Alexa Media Player</label><select data-contact="${id}" data-ckey="alexa_entity"><option value="">Kein Alexa-Gerät</option>${this._selectOptions(mediaPlayers, c.alexa_entity || "")}</select></div>
              <div><label>Benachrichtigungsdienste (Mehrfachauswahl)</label><select multiple size="3" data-contact-services="${id}">${this._selectOptions(notifyOptions, c.default_channels || [])}</select><p class="helper-text">Die individuellen Zielparameter werden nach Auswahl im Dienstprofil gepflegt.</p></div>
              ${c.whatsapp_group_jid !== undefined ? "" : `<div style="grid-column:1/-1">
                <label>WhatsApp-Nummern dieser Person (E.164 oder nationale Nummer)</label>
                ${numbers.map((number, numberIdx) => `
                  <div style="display:flex;gap:8px;margin:6px 0">
                    <input type="tel" data-wa-contact="${id}" data-wa-num="${numberIdx}" value="${this._escapeHtml(number)}" placeholder="+49 151 23456789" inputmode="tel" />
                    <button class="pill-btn danger" data-del-wa="${id}" data-wa-num="${numberIdx}" aria-label="Nummer entfernen">Entfernen</button>
                  </div>`).join("")}
                <button class="pill-btn tonal" data-add-wa="${id}">+ WhatsApp-Nummer hinzufügen</button>
                ${c.person_entity ? "" : `<p class="helper-text">Externer Kontakt: keine HA-Person erforderlich.</p>`}
              </div>`}
              <div>
                <label style="display:flex;align-items:center;gap:6px;margin-top:18px">
                  <input type="checkbox" style="width:auto" data-contact-chk="${id}" ${c.whatsapp_only ? "checked" : ""} /> Implizit WhatsApp-Only
                </label>
              </div>
              <div style="display:flex;align-items:end">
                ${c.person_entity ? "" : `<button class="pill-btn danger" data-del-contact="${id}">Entfernen</button>`}
              </div>
            </div>
          `;
              }
            )
            .join("")}
          <div class="grid-2" style="margin-top:12px">
            <div><label>Person zum Telefonbuch hinzufügen</label><select id="new-contact-person"><option value="">Person auswählen</option>${this._selectOptions(unlinkedPersons)}</select></div>
            <div style="display:flex;align-items:end"><button class="pill-btn tonal" id="btn-add-contact" ${unlinkedPersons.length ? "" : "disabled"}>+ Person übernehmen</button></div>
            <div><label>Externer Kontakt ohne HA-Konto</label><input id="new-external-name" list="contact-name-options" placeholder="Name auswählen oder eingeben" /></div>
            <div style="display:flex;align-items:end"><button class="pill-btn tonal" id="btn-add-external">+ Externen Kontakt</button></div>
          </div>
          <div style="margin-top:12px"><button class="pill-btn tonal" id="btn-add-wa-group">+ WhatsApp-Gruppe hinzufügen</button></div>
        </div>

        <div class="card">
          <h2>Empfängergruppen</h2>
          <p>Gruppen verwenden nur bestehende Kontakte und Gruppen. Änderungen werden als Mehrfachauswahl gespeichert.</p>
          ${groupEntries
            .map(
              ([gid, members]) => `
            <div class="grid-2" style="margin-bottom:10px">
              <input value="${this._escapeHtml((cfg.group_labels || {})[gid] || gid)}" data-group-label="${this._escapeHtml(gid)}" />
              <select data-group="${gid}" multiple size="4">${this._selectOptions(this._contactOptions(members, true), members || [])}</select>
              ${["home", "all", "family", "friends", "whatsapp_groups"].includes(gid) ? "" : `<button class="pill-btn danger" data-del-group="${this._escapeHtml(gid)}">Gruppe löschen</button>`}
            </div>
          `
            )
            .join("")}
          <div style="display:flex;gap:10px;margin-top:12px">
            <input id="new-group-id" list="group-name-options" placeholder="Neue Gruppe (z. B. Arbeit)" /><datalist id="group-name-options">${["home", "friends", "all", "family", "whatsapp_groups"].filter((name) => !cfg.groups?.[name]).map((name) => `<option value="${name}"></option>`).join("")}</datalist>
            <button class="pill-btn tonal" id="btn-add-group">+ Gruppe hinzufügen</button>
          </div>
        </div>
      `;
    }

    if (this._activeTab === "channels") {
      const s = cfg.settings || {};
      const channelChoices = [
        { value: "mobile", label: "Mobile App" },
        { value: "persistent", label: "Persistent Notification" },
        { value: "telegram", label: "Telegram" },
        { value: "discord", label: "Discord" },
        { value: "whatsapp", label: "WhatsApp" },
        { value: "alexa", label: "Alexa TTS" },
        { value: "ntfy", label: "Ntfy" },
        { value: "pushover", label: "Pushover" },
        { value: "gotify", label: "Gotify" },
        { value: "signal", label: "Signal" },
      ];
      const prefixes = [
        { value: "491", label: "Deutschland · Mobilnummer ohne führende 0 (+49 1…)" },
        { value: "49", label: "Deutschland (+49)" },
        { value: "43", label: "Österreich (+43)" },
        { value: "41", label: "Schweiz (+41)" },
        { value: "44", label: "Vereinigtes Königreich (+44)" },
        { value: "1", label: "USA / Kanada (+1)" },
        { value: "61", label: "Australien (+61)" },
      ];
      const actionServices = this._availableActions.filter((action) => action.startsWith("rest_command.") || action.startsWith("notify."));
      const channelRows = channelChoices.map((channel) => `
        <label style="display:flex;align-items:center;gap:8px;padding:8px 0">
          <input type="checkbox" style="width:auto" data-channel-enabled="${channel.value}" ${cfg.channels?.[channel.value]?.enabled === false ? "" : "checked"} />
          ${channel.label}
        </label>`).join("");
      return `
        <div class="card">
          <h2>Fallback und Standardkanal</h2>
          <div class="grid-2">
            <div>
              <label>Fallback-Person</label>
              <select id="set-admin">${this._selectOptions(this._persons.map((person) => ({ value: person.entity_id, label: `${person.name} (${person.entity_id})` })), s.admin_user || "")}</select>
            </div>
            <div>
              <label>Standardkanal</label>
              <select id="set-default-ch">${this._selectOptions(channelChoices, s.default_channel || "mobile")}</select>
            </div>
            <div>
              <label>WhatsApp-Ländervorwahl</label>
              <select id="set-wa-prefix">${this._selectOptions(prefixes, s.whatsapp_country_prefix || "491")}</select>
            </div>
            <div><label>WhatsApp-Absenderkonto</label><select id="set-wa-account"><option value="">Automatisch erkennen</option>${this._selectOptions(this._whatsappAccounts || [], cfg.channels.whatsapp?.account || "")}</select></div>
            <div>
              <label>Mobile App Fallback-Service</label>
              <select id="set-mobile-fallback"><option value="">Ersten verfügbaren Dienst verwenden</option>${this._selectOptions(this._notifyServices, s.mobile_fallback_service || "")}</select>
            </div>
            <div>
              <label>Telegram Notify-Service</label>
              <select id="ch-telegram-ent"><option value="">Telegram-Integration auswählen</option>${this._selectOptions(this._notifyServices, cfg.channels.telegram?.entity_id || "")}</select>
            </div>
            <div>
              <label>Discord-Service</label>
              <select id="ch-discord-srv"><option value="">Discord-Service auswählen</option>${this._selectOptions(actionServices, cfg.channels.discord?.service || "")}</select>
            </div>
          </div>
          <div class="grid-2" style="margin-top:12px">
            ${["ntfy", "pushover", "gotify", "signal"].map((channel) => `
              <div><label>${channel[0].toUpperCase()}${channel.slice(1)} Notify-Service</label><select data-channel-service="${channel}"><option value="">Dienst auswählen</option>${this._selectOptions(this._notifyServices, cfg.channels?.[channel]?.service || `notify.${channel}`)}</select></div>
            `).join("")}
            <div><label>Telegram-Format</label><select data-channel-value="telegram" data-channel-key="parse_mode">${this._selectOptions(["markdown", "html", "plain"], cfg.channels.telegram?.parse_mode || "markdown")}</select></div>
            <div><label>Alexa-Ausgabe</label><select data-channel-value="alexa" data-channel-key="default_type">${this._selectOptions(["tts", "announce", "push"], cfg.channels.alexa?.default_type || "tts")}</select></div>
            <label style="display:flex;align-items:center;gap:8px"><input type="checkbox" style="width:auto" id="include-alexa" ${s.include_alexa_in_all ? "checked" : ""} /> Alexa bei „Alle“ einschließen</label>
          </div>
          <h3 style="margin-top:16px">Verfügbare Kanäle in „Alle“</h3>
          <div class="grid-3">${channelRows}</div>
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
            <p class="helper-text">Der Dienstname wird automatisch aus dem Skriptnamen gebildet und kann danach im Profil angepasst werden.</p>
          </div>
          <button class="pill-btn tonal" id="btn-import-script" style="margin-top:12px">Skript importieren</button>
          <div style="margin-top:18px"><label>YAML direkt importieren (vollständige Logik bleibt erhalten)</label>
            <textarea id="yaml-import-source" rows="9" placeholder="alias: Türklingel\nsequence:\n  - action: notify.send_message\n    ..."></textarea>
            <div style="display:flex;gap:8px;margin-top:8px;align-items:center"><input id="yaml-import-file" type="file" accept=".yaml,.yml,text/yaml" /><select id="yaml-import-selected"><option value="">Skript auswählen …</option>${this._scripts.map((sc) => `<option value="${this._escapeHtml(sc.entity_id)}">${this._escapeHtml(sc.name)}</option>`).join("")}</select><button class="pill-btn tonal" id="btn-import-yaml">YAML prüfen und übernehmen</button></div>
          </div>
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
                  <input list="profile-service-options" data-prof-idx="${idx}" data-pkey="service_name" value="${this._escapeHtml(prof.service_name)}" />
                </div>
                <div>
                  <label>Anzeigename</label>
                  <input list="profile-name-options" data-prof-idx="${idx}" data-pkey="friendly_name" value="${this._escapeHtml(prof.friendly_name)}" />
                </div>
              </div>
              <div style="margin-top:10px">
                ${prof.script ? `<details open><summary>Originale Skriptlogik (YAML)</summary><div data-native-yaml-editor="${idx}"></div><textarea class="profile-yaml" data-profile-yaml="${idx}" rows="10">${this._escapeHtml(prof.source_yaml || JSON.stringify(prof.script, null, 2))}</textarea><p class="helper-text">Die vollständige Aktionsfolge wird beim Speichern durch Home Assistant validiert.</p></details>` : ""}
                ${(prof.import_warnings || []).length
                  ? `<div style="color:var(--warning-color);margin-bottom:10px"><strong>Importhinweise:</strong><ul>${prof.import_warnings
                      .map((warning) => `<li>${this._escapeHtml(warning)}</li>`)
                      .join("")}</ul></div>`
                  : ""}
                <strong>Aktionen (${(prof.steps || []).length})</strong>
                ${(prof.steps || [])
                  .map((st, sIdx) => this._renderStepEditor(st, idx, sIdx))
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
          <datalist id="profile-service-options"><option value="notify"></option><option value="doorbell"></option><option value="alarm"></option><option value="welcome"></option></datalist>
          <datalist id="profile-name-options"><option value="Benachrichtigung"></option><option value="Türklingel"></option><option value="Sicherheitsmeldung"></option><option value="Waschmaschine fertig"></option></datalist>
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
    root.addEventListener("input", () => { this._dirty = true; });
    root.addEventListener("change", () => { this._dirty = true; });
    root.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (this._dirty && btn.dataset.tab && btn.dataset.tab !== this._activeTab) {
          this._statusMsg = "Ungespeicherte Änderungen bleiben im Entwurf."
        }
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
        el.addEventListener(el.tagName === "SELECT" || el.type === "checkbox" ? "change" : "input", (e) => {
          if (e.target.type === "checkbox") {
            obj[key] = e.target.checked;
          } else if (e.target.tagName === "SELECT" && e.target.multiple) {
            obj[key] = Array.from(e.target.selectedOptions).map((option) => option.value);
          } else {
            obj[key] = e.target.value;
          }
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
        if (t === "all") {
          this._testPayload.type = arr.includes("all") ? [] : ["all"];
        } else {
          this._testPayload.type = arr.includes(t)
            ? arr.filter((x) => x !== t)
            : [...arr.filter((x) => x !== "all"), t];
        }
        this._render();
      });
    });

    const cameraSelect = root.querySelector("#test-camera");
    if (cameraSelect) {
      cameraSelect.addEventListener("change", (e) => {
        if (e.target.value) {
          this._testPayload.image = e.target.value;
          const imageInput = root.querySelector("#test-image");
          if (imageInput) imageInput.value = e.target.value;
        }
      });
    }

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
      inp.addEventListener(inp.tagName === "SELECT" ? "change" : "input", (e) => {
        const idx = Number(inp.dataset.actIdx);
        this._testPayload.actions[idx][inp.dataset.actKey] = e.target.type === "checkbox"
          ? e.target.checked
          : e.target.value;
      });
    });

    const runBtn = root.querySelector("#btn-run-test");
    if (runBtn) runBtn.addEventListener("click", () => this._runTest());

    root.querySelectorAll("[data-contact]").forEach((inp) => {
      inp.addEventListener(inp.tagName === "SELECT" ? "change" : "input", (e) => {
        const key = inp.dataset.contact;
        const contact = this._config.contacts[key];
        const value = e.target.value;
        contact[inp.dataset.ckey] = value;
        if (inp.dataset.ckey === "person_entity" && value) {
          const person = this._persons.find((item) => item.entity_id === value);
          if (person) contact.display_name = person.name;
          const otherKey = Object.entries(this._config.contacts).find(
            ([otherId, other]) => otherId !== key && other.person_entity === value
          )?.[0];
          if (otherKey) {
            const other = this._config.contacts[otherKey];
            contact.whatsapp_numbers = [
              ...new Set([
                ...(Array.isArray(other.whatsapp_numbers) ? other.whatsapp_numbers : []),
                ...(other.whatsapp ? [other.whatsapp] : []),
                ...(Array.isArray(contact.whatsapp_numbers) ? contact.whatsapp_numbers : []),
                ...(contact.whatsapp ? [contact.whatsapp] : []),
              ].filter(Boolean)),
            ];
            contact.whatsapp = "";
            contact.whatsapp_group_jid ||= other.whatsapp_group_jid;
            contact.mobile_service ||= other.mobile_service;
            contact.alexa_entity ||= other.alexa_entity;
            contact.telegram_entity ||= other.telegram_entity;
            contact.whatsapp_only ||= other.whatsapp_only;
            delete this._config.contacts[otherKey];
            for (const members of Object.values(this._config.groups || {})) {
              for (let idx = 0; idx < members.length; idx += 1) {
                if (members[idx] === otherKey) members[idx] = key;
              }
            }
          }
          this._render();
        }
      });
    });
    root.querySelectorAll("[data-contact-chk]").forEach((chk) => {
      chk.addEventListener("change", (e) => {
        this._config.contacts[chk.dataset.contactChk].whatsapp_only = e.target.checked;
      });
    });
    root.querySelectorAll("[data-contact-services]").forEach((select) => {
      select.addEventListener("change", (e) => {
        const contact = this._config.contacts[select.dataset.contactServices];
        contact.default_channels = Array.from(e.target.selectedOptions).map((option) => option.value);
      });
    });
    root.querySelectorAll("[data-del-contact]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.delContact;
        const affected = Object.entries(this._config.groups || {}).filter(([, members]) => members.includes(key)).map(([name]) => name);
        if (affected.length && !window.confirm(`Kontakt ist in ${affected.length} Gruppe(n) enthalten. Wirklich entfernen?`)) return;
        delete this._config.contacts[key];
        for (const members of Object.values(this._config.groups || {})) {
          const filtered = members.filter((member) => member !== key);
          members.splice(0, members.length, ...filtered);
        }
        this._render();
      });
    });
    const addContactBtn = root.querySelector("#btn-add-contact");
    if (addContactBtn) {
      addContactBtn.addEventListener("click", () => {
        const personId = root.querySelector("#new-contact-person").value;
        const person = this._persons.find((item) => item.entity_id === personId);
        const existingKey = Object.entries(this._config.contacts).find(([, contact]) => contact.person_entity === personId)?.[0];
        const key = existingKey || personId;
        if (person && !this._config.contacts[key]) {
          this._config.contacts[key] = {
            display_name: person.name,
            person_entity: person.entity_id,
            mobile_service: "",
            whatsapp: "",
            whatsapp_numbers: [],
            whatsapp_only: false,
            alexa_entity: "",
          };
          this._render();
        }
      });
    }
    const addExternalBtn = root.querySelector("#btn-add-external");
    if (addExternalBtn) addExternalBtn.addEventListener("click", () => {
      const name = (root.querySelector("#new-external-name")?.value || "").trim();
      if (!name) return;
      const base = name.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "kontakt";
      let key = base; let index = 2;
      while (this._config.contacts[key]) key = `${base}_${index++}`;
      this._config.contacts[key] = { id: key, kind: "external", display_name: name, person_entity: "", mobile_service: "", whatsapp_numbers: [], phone_numbers: [], default_channels: [], services: {}, whatsapp_only: false, alexa_entity: "" };
      this._dirty = true; this._render();
    });
    root.querySelectorAll("[data-add-wa]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const contact = this._config.contacts[btn.dataset.addWa];
        if (!Array.isArray(contact.whatsapp_numbers) || !contact.whatsapp_numbers.length) {
          contact.whatsapp_numbers = contact.whatsapp ? [contact.whatsapp] : [];
        }
        contact.whatsapp_numbers.push("");
        contact.whatsapp = "";
        this._render();
      });
    });
    root.querySelectorAll("[data-wa-contact]").forEach((input) => {
      input.addEventListener("input", (e) => {
        const contact = this._config.contacts[input.dataset.waContact];
        if (!Array.isArray(contact.whatsapp_numbers) || !contact.whatsapp_numbers.length) {
          contact.whatsapp_numbers = contact.whatsapp ? [contact.whatsapp] : [];
        }
        contact.whatsapp_numbers[Number(input.dataset.waNum)] = e.target.value;
        contact.whatsapp = "";
      });
    });
    root.querySelectorAll("[data-del-wa]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const contact = this._config.contacts[btn.dataset.delWa];
        if (!Array.isArray(contact.whatsapp_numbers) || !contact.whatsapp_numbers.length) {
          contact.whatsapp_numbers = contact.whatsapp ? [contact.whatsapp] : [];
        }
        contact.whatsapp_numbers.splice(Number(btn.dataset.waNum), 1);
        contact.whatsapp = "";
        this._render();
      });
    });
    root.querySelectorAll("[data-wa-group]").forEach((input) => {
      input.addEventListener("input", (e) => {
        this._config.contacts[input.dataset.waGroup].whatsapp_group_jid = e.target.value.trim();
      });
    });
    const addWaGroupBtn = root.querySelector("#btn-add-wa-group");
    if (addWaGroupBtn) {
      addWaGroupBtn.addEventListener("click", () => {
        let index = 1;
        let key = `whatsapp_group_${index}`;
        while (this._config.contacts[key]) {
          index += 1;
          key = `whatsapp_group_${index}`;
        }
        this._config.contacts[key] = {
          display_name: `WhatsApp-Gruppe ${index}`,
          person_entity: "",
          mobile_service: "",
          whatsapp: "",
          whatsapp_numbers: [],
          whatsapp_group_jid: "",
          whatsapp_only: true,
          alexa_entity: "",
        };
        this._config.groups.whatsapp_groups ||= [];
        this._config.groups.whatsapp_groups.push(key);
        this._render();
      });
    }
    root.querySelectorAll("[data-group]").forEach((inp) => {
      inp.addEventListener("change", (e) => {
        this._config.groups[inp.dataset.group] = Array.from(e.target.selectedOptions).map((option) => option.value);
      });
    });
    root.querySelectorAll("[data-group-label]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        this._config.group_labels = this._config.group_labels || {};
        this._config.group_labels[inp.dataset.groupLabel] = e.target.value;
      });
    });
    root.querySelectorAll("[data-del-group]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.delGroup;
        if (!window.confirm(`Gruppe ${key} wirklich löschen?`)) return;
        delete this._config.groups[key];
        delete this._config.group_labels?.[key];
        for (const members of Object.values(this._config.groups || {})) {
          const index = members.indexOf(key); if (index >= 0) members.splice(index, 1);
        }
        this._render();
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
      bindVal("#set-mobile-fallback", this._config.settings, "mobile_fallback_service");
      if (this._config.channels?.whatsapp) bindVal("#set-wa-account", this._config.channels.whatsapp, "account");
      if (this._config.channels?.telegram) {
        bindVal("#ch-telegram-ent", this._config.channels.telegram, "entity_id");
        bindVal('[data-channel-value="telegram"]', this._config.channels.telegram, "parse_mode");
      }
      if (this._config.channels?.discord) {
        bindVal("#ch-discord-srv", this._config.channels.discord, "service");
      }
      for (const channel of ["ntfy", "pushover", "gotify", "signal"]) {
        const select = root.querySelector(`[data-channel-service="${channel}"]`);
        if (select) {
          select.addEventListener("change", (e) => {
            this._config.channels[channel].service = e.target.value;
          });
        }
      }
      if (this._config.channels?.alexa) {
        bindVal('[data-channel-value="alexa"]', this._config.channels.alexa, "default_type");
      }
      bindVal("#include-alexa", this._config.settings, "include_alexa_in_all");
      root.querySelectorAll("[data-channel-enabled]").forEach((checkbox) => {
        checkbox.addEventListener("change", (e) => {
          this._config.channels[checkbox.dataset.channelEnabled].enabled = e.target.checked;
        });
      });
    }

    const impBtn = root.querySelector("#btn-import-script");
    if (impBtn) {
      impBtn.addEventListener("click", () => {
        const sc = root.querySelector("#import-script-select").value;
        this._importScript(sc);
      });
    }
    const yamlImportBtn = root.querySelector("#btn-import-yaml");
    const yamlImportFile = root.querySelector("#yaml-import-file");
    if (yamlImportFile) yamlImportFile.addEventListener("change", () => {
      const file = yamlImportFile.files?.[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => { const source = root.querySelector("#yaml-import-source"); if (source) source.value = String(reader.result || ""); };
      reader.readAsText(file);
    });
    if (yamlImportBtn) yamlImportBtn.addEventListener("click", async () => {
      const source = root.querySelector("#yaml-import-source")?.value || "";
      if (!source.trim()) return;
      try {
        const res = await this._hass.callWS({
          type: "notification_engine_builder/import_script",
          script_entity_id: "yaml.import",
          yaml: source,
          selected: root.querySelector("#yaml-import-selected")?.value || undefined,
        });
        this._config.custom_profiles = this._config.custom_profiles || [];
        this._config.custom_profiles.push(res.profile);
        this._dirty = true;
        this._statusMsg = "YAML verlustfrei übernommen. Vor dem Speichern wird es durch Home Assistant validiert.";
        this._render();
      } catch (err) { this._statusMsg = `YAML-Importfehler: ${err.message || err}`; this._render(); }
    });
    root.querySelectorAll("[data-profile-yaml]").forEach((area) => {
      area.addEventListener("change", () => {
        const index = Number(area.dataset.profileYaml);
        this._config.custom_profiles[index].source_yaml = area.value;
      });
    });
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
      inp.addEventListener(inp.tagName === "SELECT" ? "change" : "input", (e) => {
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
          action: "persistent_notification.create",
          target: {},
          data: { title: "{{ title }}", message: "{{ message }}" },
          enabled: true,
        });
        this._render();
      });
    });
    root.querySelectorAll("[data-step-prof]").forEach((inp) => {
      inp.addEventListener(inp.tagName === "SELECT" || inp.type === "checkbox" ? "change" : "input", (e) => {
        const prof = this._config.custom_profiles[Number(inp.dataset.stepProf)];
        const st = prof.steps[Number(inp.dataset.stepIdx)];
        if (inp.dataset.skey === "action-domain") {
          const domain = e.target.value;
          const nextAction = this._availableActions.find((action) => action.startsWith(`${domain}.`));
          st.action = nextAction || "";
          st.data = {};
          st.target = {};
          this._render();
        } else if (inp.dataset.skey === "action-service") {
          const domain = st.action?.split(".")[0] || root.querySelector(`[data-step-prof="${inp.dataset.stepProf}"][data-step-idx="${inp.dataset.stepIdx}"][data-skey="action-domain"]`)?.value;
          st.action = domain && e.target.value ? `${domain}.${e.target.value}` : "";
          st.data = {};
          st.target = {};
          this._render();
        } else if (inp.dataset.fieldKey && inp.dataset.fieldChild) {
          const childValue = e.target.type === "checkbox"
            ? e.target.checked
            : e.target.tagName === "SELECT" && e.target.multiple
              ? Array.from(e.target.selectedOptions).map((option) => option.value)
              : e.target.type === "number"
                ? (e.target.value === "" ? "" : Number(e.target.value))
                : e.target.value;
          st.data = st.data || {};
          st.data[inp.dataset.fieldKey] = st.data[inp.dataset.fieldKey] || {};
          st.data[inp.dataset.fieldKey][inp.dataset.fieldChild] = childValue;
        } else if (inp.dataset.fieldKey && inp.dataset.fieldTargetKey) {
          st.data = st.data || {};
          st.data[inp.dataset.fieldKey] = st.data[inp.dataset.fieldKey] || {};
          st.data[inp.dataset.fieldKey][inp.dataset.fieldTargetKey] = Array.from(e.target.selectedOptions).map((option) => option.value);
        } else if (inp.dataset.fieldKey) {
          let value;
          if (e.target.type === "checkbox") value = e.target.checked;
          else if (e.target.tagName === "SELECT" && e.target.multiple) {
            value = Array.from(e.target.selectedOptions).map((option) => option.value);
          } else if (e.target.type === "number") value = e.target.value === "" ? "" : Number(e.target.value);
          else value = e.target.value;
          st.data = st.data || {};
          st.data[inp.dataset.fieldKey] = value;
        } else {
          // Keep the action profile unchanged for controls outside a described service field.
        }
      });
    });
    root.querySelectorAll("[data-target-key]").forEach((select) => {
      select.addEventListener("change", (e) => {
        const prof = this._config.custom_profiles[Number(select.dataset.stepProf)];
        const st = prof.steps[Number(select.dataset.stepIdx)];
        st.target = st.target || {};
        st.target[select.dataset.targetKey] = Array.from(e.target.selectedOptions).map((option) => option.value);
      });
    });
    root.querySelectorAll("[data-add-object-child]").forEach((button) => {
      button.addEventListener("click", () => {
        const prof = this._config.custom_profiles[Number(button.dataset.addObjectChild)];
        const step = prof.steps[Number(button.dataset.stepIdx)];
        const select = Array.from(root.querySelectorAll("[data-add-object-key]")).find(
          (item) => item.dataset.addObjectKey === button.dataset.objectKey
            && item.dataset.stepProf === button.dataset.addObjectChild
            && item.dataset.stepIdx === button.dataset.stepIdx
        );
        const childKey = select?.value;
        if (!childKey) return;
        step.data = step.data || {};
        step.data[button.dataset.objectKey] = step.data[button.dataset.objectKey] || {};
        step.data[button.dataset.objectKey][childKey] = "";
        this._render();
      });
    });
    root.querySelectorAll("[data-remove-object-child]").forEach((button) => {
      button.addEventListener("click", () => {
        const prof = this._config.custom_profiles[Number(button.dataset.removeObjectChild)];
        const step = prof.steps[Number(button.dataset.stepIdx)];
        delete step.data?.[button.dataset.objectKey]?.[button.dataset.childKey];
        this._render();
      });
    });
    root.querySelectorAll("[data-del-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const prof = this._config.custom_profiles[Number(btn.dataset.delStep)];
        prof.steps.splice(Number(btn.dataset.stepIdx), 1);
        this._render();
      });
    });

    // Home Assistant's own action editor is preferred when the current
    // frontend exposes it. The surrounding controls remain the compatible
    // fallback for older cores and for a cold-loaded custom panel.
    root.querySelectorAll("[data-native-action-editor]").forEach((host) => {
      const [profileIdx, stepIdx] = host.dataset.nativeActionEditor.split(":").map(Number);
      const step = this._config.custom_profiles?.[profileIdx]?.steps?.[stepIdx];
      if (!step || !customElements.get("ha-service-control")) return;
      const editor = document.createElement("ha-service-control");
      editor.hass = this._hass;
      editor.value = { action: step.action || "", target: step.target || {}, data: step.data || {} };
      editor.addEventListener("value-changed", (event) => {
        const value = event.detail?.value || {};
        Object.assign(step, { action: value.action || "", target: value.target || {}, data: value.data || {} });
        this._dirty = true;
      });
      host.replaceChildren(editor);
    });
    root.querySelectorAll("[data-native-yaml-editor]").forEach((host) => {
      if (!customElements.get("ha-yaml-editor")) return;
      const index = Number(host.dataset.nativeYamlEditor);
      const profile = this._config.custom_profiles?.[index];
      if (!profile) return;
      const editor = document.createElement("ha-yaml-editor");
      editor.hass = this._hass;
      editor.defaultValue = profile.source_yaml || "";
      editor.addEventListener("value-changed", (event) => {
        profile.source_yaml = event.detail?.value || "";
        this._dirty = true;
      });
      host.replaceChildren(editor);
    });

    const yamlBtn = root.querySelector("#btn-refresh-yaml");
    if (yamlBtn) yamlBtn.addEventListener("click", () => this._loadYamlExport());
  }
}

if (!customElements.get("notification-engine-panel")) {
  customElements.define("notification-engine-panel", NotificationEnginePanel);
}
