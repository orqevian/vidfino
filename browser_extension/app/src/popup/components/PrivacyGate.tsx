import {Button, makeStyles, Spinner, tokens} from "@fluentui/react-components";
import {useEffect, useState, type ReactNode} from "react";
import {IS_STORE_BUILD, PRIVACY_CONSENT_KEY} from "../../shared/distribution";

const useStyles = makeStyles({
  root: {padding: "24px", display: "flex", flexDirection: "column", gap: "16px", overflowY: "auto",
    backgroundColor: tokens.colorNeutralBackground1, color: tokens.colorNeutralForeground1, height: "100%", boxSizing: "border-box"},
  logo: {width: "40px", height: "40px"},
  title: {margin: 0, fontSize: "22px", lineHeight: "28px", letterSpacing: "-0.5px"},
  text: {margin: 0, fontSize: "13px", lineHeight: "21px", color: tokens.colorNeutralForeground2},
  list: {margin: 0, paddingLeft: "18px", display: "flex", flexDirection: "column", gap: "10px", fontSize: "13px", lineHeight: "21px"},
  link: {color: tokens.colorBrandForegroundLink},
  action: {minHeight: "40px", flexShrink: 0},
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
    <img className={styles.logo} src="mark.svg" alt="" />
    <h1 id="privacy-title" className={styles.title}>{text("privacyTitle")}</h1>
    <p className={styles.text}>{text("privacyIntro")}</p>
    <ul className={styles.list}>
      <li>{text(IS_STORE_BUILD ? "privacyDataStore" : "privacyDataLocal")}</li>
      <li>{text("privacyDestination")}</li>
      <li>{text("privacyRetention")}</li>
      <li>{text("privacyRights")}</li>
    </ul>
    <a className={styles.link} href={chrome.runtime.getURL("PRIVACY.html")} target="_blank" rel="noreferrer">{text("privacyPolicy")}</a>
    {error ? <p role="alert" className={styles.text}>{error}</p> : null}
    <Button className={styles.action} appearance="primary" disabled={busy} onClick={() => void approve()}>
      {text("privacyAccept")}
    </Button>
    <p className={styles.text}>{text("privacyDecline")}</p>
  </section>;
}
