import {Button, makeStyles, Spinner, tokens} from "@fluentui/react-components";
import {useEffect, useState, type ReactNode} from "react";
import {IS_STORE_BUILD, PRIVACY_CONSENT_KEY} from "../../shared/distribution";

const useStyles = makeStyles({
  root: {display: "flex", flexDirection: "column", overflow: "hidden", minHeight: 0,
    backgroundColor: tokens.colorNeutralBackground1, color: tokens.colorNeutralForeground1, height: "100%", boxSizing: "border-box"},
  header: {padding: "20px 20px 16px", flexShrink: 0, display: "flex", flexDirection: "column", gap: "12px"},
  brand: {display: "flex", alignItems: "center", gap: "12px"},
  logo: {width: "32px", height: "32px", flexShrink: 0},
  title: {margin: 0, fontSize: "20px", lineHeight: "26px", letterSpacing: "-0.5px"},
  text: {margin: 0, fontSize: "13px", lineHeight: "20px", color: tokens.colorNeutralForeground2},
  body: {flex: 1, minHeight: 0, overflowY: "auto", padding: "0 20px 16px", display: "flex", flexDirection: "column", gap: "16px"},
  list: {margin: 0, paddingLeft: "18px", display: "flex", flexDirection: "column", gap: "14px", fontSize: "13px", lineHeight: "20px"},
  link: {color: tokens.colorBrandForegroundLink, fontSize: "13px", lineHeight: "20px"},
  footer: {padding: "14px 20px 16px", flexShrink: 0, borderTop: `1px solid ${tokens.colorNeutralStroke2}`,
    backgroundColor: tokens.colorNeutralBackground1, display: "flex", flexDirection: "column", gap: "10px"},
  actions: {display: "flex", gap: "8px"},
  action: {minHeight: "40px", flex: 1},
  defer: {minHeight: "40px"},
  note: {margin: 0, fontSize: "11px", lineHeight: "16px", color: tokens.colorNeutralForeground3},
});

export function PrivacyGate({children}: {children: ReactNode}) {
  const styles = useStyles();
  const [approved, setApproved] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    void chrome.storage.local.get({[PRIVACY_CONSENT_KEY]: false})
      .then(state => setApproved(state[PRIVACY_CONSENT_KEY] === true))
      .catch(() => setApproved(false));
  }, []);
  const text = (key: string) => chrome.i18n.getMessage(key);
  async function approve() {
    setBusy(true);
    setError("");
    try {
      const result = await chrome.runtime.sendMessage({type: "privacy_accept"});
      if (!result?.ok) { throw new Error(text("privacyAcceptFailed")); }
      setApproved(true);
    } catch {
      setError(text("privacyAcceptFailed"));
    } finally { setBusy(false); }
  }
  if (approved === null) { return <div className={styles.root}><Spinner size="small" /></div>; }
  if (approved) { return <>{children}</>; }
  return <section className={styles.root} aria-labelledby="privacy-title">
    <div className={styles.header}>
      <div className={styles.brand}>
        <img className={styles.logo} src="mark.svg" alt="" />
        <h1 id="privacy-title" className={styles.title}>{text("privacyTitle")}</h1>
      </div>
      <p className={styles.text}>{text("privacyIntro")}</p>
    </div>
    <div className={styles.body} data-privacy-content>
      <ul className={styles.list}>
        <li>{text(IS_STORE_BUILD ? "privacyDataStore" : "privacyDataLocal")}</li>
        <li>{text("privacyDestination")}</li>
        <li>{text("privacyRetention")}</li>
      </ul>
      <p className={styles.text}>{text("privacyRights")}</p>
      <a className={styles.link} href={chrome.runtime.getURL("PRIVACY.html")} target="_blank" rel="noreferrer">{text("privacyPolicy")}</a>
    </div>
    <footer className={styles.footer}>
      {error ? <p role="alert" className={styles.text}>{error}</p> : null}
      <div className={styles.actions}>
        <Button className={styles.defer} appearance="subtle" disabled={busy} onClick={() => window.close()}>{text("privacyLater")}</Button>
        <Button data-privacy-accept className={styles.action} appearance="primary" disabled={busy} onClick={() => void approve()}>
          {text("privacyAccept")}
        </Button>
      </div>
      <p className={styles.note}>{text("privacyDecline")}</p>
    </footer>
  </section>;
}
