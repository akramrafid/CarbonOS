import { useState, useEffect, useRef } from 'react';
import { FASTAPI_API_URL, authFetch } from '../constants';
import { isExportable } from '../constants/analysisContract';
import { useCarbonDroneVerification } from './useCarbonDroneVerification';
import { useCarbonModelSettings } from './useCarbonModelSettings';

const bytesToHex = (buf) => Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, '0')).join('');

export const useCarbonVerraProvenance = ({ selectedJob, showToast }) => {
  const droneState = useCarbonDroneVerification({ showToast });
  const modelState = useCarbonModelSettings({ showToast });
  const validatorKeyPairRef = useRef(null);

  const [verifyingLedger, setVerifyingLedger] = useState(false);
  const [ledgerStatus, setLedgerStatus] = useState({
    verified: false,
    total_records: 0,
    chain_valid: false,
    last_verified: null
  });
  const [copiedHash, setCopiedHash] = useState(false);

  const copyToClipboard = (text, label = 'Digest') => {
    if (navigator?.clipboard) {
      navigator.clipboard.writeText(text);
      setCopiedHash(true);
      showToast(`${label} copied to clipboard`, 'success');
      setTimeout(() => setCopiedHash(false), 2500);
    }
  };

  const triggerDossierDownload = async (jobId, format = 'pdf') => {
    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/report/audit-dossier/${encodeURIComponent(jobId)}?format=${encodeURIComponent(format)}`);
      if (!res.ok) {
        showToast(`Failed to download Audit Dossier (HTTP ${res.status}).`, 'error');
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `VVB_Audit_Dossier_${String(jobId).slice(0, 8)}.${format === 'md' || format === 'markdown' ? 'md' : 'pdf'}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      showToast(`Downloaded Verra VM0047 Audit Dossier (${format.toUpperCase()}).`, 'success');
    } catch {
      showToast('Audit dossier download requires live backend connectivity.', 'error');
    }
  };

  const handleVerifyChain = async () => {
    setVerifyingLedger(true);
    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/provenance/verify-chain`);
      if (res.ok) {
        const data = await res.json();
        const isValid = Boolean(data.valid);
        const count = Number(data.records_checked ?? 0);
        setLedgerStatus({
          verified: isValid,
          total_records: count,
          chain_valid: isValid,
          last_verified: new Date().toISOString()
        });
        if (isValid) {
          showToast(`SHA-256 Ledger Verified: All ${count} blocks cryptographically intact!`, 'success');
        } else {
          showToast(`Integrity warning at block ${data.broken_at || 'unknown'}: ${data.reason || 'hash mismatch'}`, 'error');
        }
      } else {
        setLedgerStatus({ verified: false, total_records: 0, chain_valid: false, last_verified: new Date().toISOString() });
        showToast(`Verification refused by server (HTTP ${res.status}). Cannot confirm chain integrity.`, 'error');
      }
    } catch {
      // [COMMENTED OUT FOR PERSONAL REFERENCE — never claim chain intact on network failure]
      setLedgerStatus({ verified: false, total_records: 0, chain_valid: false, last_verified: new Date().toISOString() });
      showToast('Chain verification failed: verification service unreachable.', 'error');
    } finally {
      setVerifyingLedger(false);
    }
  };

  const [provenanceSignatures, setProvenanceSignatures] = useState([]);
  const [provenanceTrust, setProvenanceTrust] = useState(null);
  const [showSignModal, setShowSignModal] = useState(false);
  const [signFormData, setSignFormData] = useState({
    validator_id: "val_demo_c",
    validator_name: "Demo signer C (fictional)",
    organization: "Demo validator C (fictional)",
    private_key_hex: ""
  });
  const [signingLedger, setSigningLedger] = useState(false);
  const [generatingKeys, setGeneratingKeys] = useState(false);
  const [showPrivateKey, setShowPrivateKey] = useState(false);
  const [generatedPublicKey, setGeneratedPublicKey] = useState(null);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        if (droneState.selectedTaskForDrone) droneState.setSelectedTaskForDrone(null);
        if (showSignModal) setShowSignModal(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [droneState.selectedTaskForDrone, showSignModal]);

  const fetchProvenanceTrust = async (resultId) => {
    const rId = resultId || (isExportable(selectedJob) ? selectedJob.id : null);
    if (!rId) return;
    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/provenance/${rId}`);
      if (res.ok) {
        const data = await res.json();
        setProvenanceSignatures(Array.isArray(data.signatures) ? data.signatures : []);
        if (data.hash_chain_intact !== undefined) {
          setLedgerStatus(prev => ({
            ...prev,
            chain_valid: data.hash_chain_intact,
            verified: data.hash_chain_intact
          }));
        }
      }
    } catch {
      // Retain default signatures
    }
  };

  // Signatures and chain status belong to one record: clear them when the selection changes, then load the new one.
  const selectedId = selectedJob?.id ?? null;
  const selectedExportable = isExportable(selectedJob);
  useEffect(() => {
    setProvenanceSignatures([]);
    setLedgerStatus({ verified: false, total_records: 0, chain_valid: false, last_verified: null });
    if (selectedExportable) fetchProvenanceTrust(selectedId);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- reload only when the selected record changes
  }, [selectedId, selectedExportable]);

  const handleGenerateKeypair = async () => {
    setGeneratingKeys(true);
    try {
      if (!globalThis.crypto?.subtle?.generateKey) {
        throw new Error('WebCrypto API unavailable');
      }
      // Generate Ed25519 keypair locally in browser WebCrypto so private keys never traverse the wire
      const kp = await globalThis.crypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
      const rawPub = await globalThis.crypto.subtle.exportKey('raw', kp.publicKey);
      const pkcs8Priv = await globalThis.crypto.subtle.exportKey('pkcs8', kp.privateKey);
      const pubHex = bytesToHex(rawPub);
      // Last 32 bytes of PKCS8 Ed25519 wrapper hold raw scalar seed; keep CryptoKey in memory ref
      const rawPrivSeedHex = bytesToHex(pkcs8Priv.slice(-32));
      validatorKeyPairRef.current = kp;
      setSignFormData(prev => ({ ...prev, private_key_hex: rawPrivSeedHex }));
      setGeneratedPublicKey(pubHex);
      copyToClipboard(pubHex, 'Client Ed25519 Public Key');
      showToast('Client-side Ed25519 keypair generated via WebCrypto! Public key copied.', 'success');
    } catch {
      // [COMMENTED OUT FOR PERSONAL REFERENCE — server private key generation & Math.random fake keys removed]
      showToast('Browser WebCrypto Ed25519 key generation unavailable in this context.', 'error');
    } finally {
      setGeneratingKeys(false);
    }
  };

  const handleSubmitSignature = async (e) => {
    e.preventDefault();
    if (!signFormData.private_key_hex && !validatorKeyPairRef.current) {
      showToast('Generate or load an Ed25519 signing key first.', 'error');
      return;
    }
    if (!isExportable(selectedJob)) {
      showToast('Only a completed server analysis can be signed. Estimates and samples cannot.', 'error');
      return;
    }
    setSigningLedger(true);
    const rId = selectedJob.id;
    try {
      // Fetch authoritative record_hash to sign locally without sending private key to backend
      const provRes = await authFetch(`${FASTAPI_API_URL}/api/carbon/provenance/${encodeURIComponent(rId)}`);
      if (!provRes.ok) {
        showToast(`Could not load provenance record to sign (HTTP ${provRes.status}).`, 'error');
        return;
      }
      const provData = await provRes.json();
      const recordHash = provData.record_hash;
      if (!recordHash || !validatorKeyPairRef.current?.privateKey || !generatedPublicKey) {
        showToast('Generate a browser WebCrypto Ed25519 keypair before submitting signature.', 'error');
        return;
      }
      const sigBuf = await globalThis.crypto.subtle.sign(
        { name: 'Ed25519' },
        validatorKeyPairRef.current.privateKey,
        new TextEncoder().encode(recordHash)
      );
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/provenance/${encodeURIComponent(rId)}/sign`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          validator_id: signFormData.validator_id,
          validator_name: signFormData.validator_name,
          validator_organization: signFormData.organization,
          public_key_hex: generatedPublicKey,
          signature_hex: bytesToHex(sigBuf),
        })
      });
      if (res.ok) {
        const data = await res.json();
        setProvenanceSignatures(prev => [{
          id: data.signature_id,
          validator_id: data.validator_id,
          validator_name: signFormData.validator_name,
          validator_organization: signFormData.organization,
          public_key: generatedPublicKey,
          signature: bytesToHex(sigBuf),
          signed_at: data.signed_at,
          cryptographically_verified: true,
        }, ...prev]);
        showToast(`Ed25519 signature verified & affixed by ${signFormData.validator_name}!`, 'success');
        setShowSignModal(false);
      } else {
        const errBody = await res.json().catch(() => ({}));
        showToast(errBody.detail || `Signature rejected (HTTP ${res.status}).`, 'error');
      }
    } catch {
      // [COMMENTED OUT FOR PERSONAL REFERENCE — fake offline signatures & derived public key slicing removed]
      showToast('Failed to submit Ed25519 signature to verification server.', 'error');
    } finally {
      setSigningLedger(false);
    }
  };

  // The bundle comes from the server only; a failed export is reported, never rebuilt from screen figures.
  const handleExportVM0047Bundle = async () => {
    if (!isExportable(selectedJob)) {
      showToast('Export needs a completed server analysis. Estimates and samples are never exported.', 'error');
      return;
    }
    const projectId = selectedJob.project_id || selectedJob.id;
    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/registry-export/vm0047/${encodeURIComponent(projectId)}`);
      if (!res.ok) {
        showToast(`The registry bundle could not be exported (HTTP ${res.status}). Nothing was downloaded.`, 'error');
        return;
      }
      const bundle = await res.json();
      const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `verra_vm0047_bundle_${projectId}_${new Date().toISOString().split('T')[0]}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      showToast('Registry bundle downloaded from the server.', 'success');
    } catch {
      showToast('The export service could not be reached. Nothing was downloaded.', 'error');
    }
  };

  return {
    ...droneState,
    ...modelState,
    verifyingLedger,
    ledgerStatus,
    copiedHash,
    copyToClipboard,
    triggerDossierDownload,
    handleVerifyChain,
    showSignModal, setShowSignModal,
    signFormData, setSignFormData,
    signingLedger,
    generatingKeys,
    handleGenerateKeypair,
    handleSubmitSignature,
    showPrivateKey, setShowPrivateKey,
    generatedPublicKey,
    provenanceSignatures,
    provenanceTrust, setProvenanceTrust,
    fetchProvenanceTrust,
    handleExportVM0047Bundle
  };
};
