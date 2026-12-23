import { preconnect } from 'react-dom';
import { workspaceMetadata } from '@/lib/pageMetadata';
import { workspaceStart } from '@/lib/workspaceStart';
import View from '@/views/platform/esg/EsgWorkspace';

const API = process.env.NEXT_PUBLIC_FASTAPI_API_URL;
const signInConfigured = Boolean(process.env.NEXT_PUBLIC_OIDC_ISSUER && process.env.NEXT_PUBLIC_OIDC_CLIENT_ID);

export const generateMetadata = workspaceMetadata;

// Rendered for each request (the root layout reads a cookie), so useSearchParams needs no Suspense boundary.
export default function Page() {
  // The first figures wait for the service: open that connection while the scripts download. Anonymous, because the
  // API uses bearer tokens and fetch() sends no credentials cross-origin.
  if (API) preconnect(API, { crossOrigin: 'anonymous' });
  return (
    <>
      {API && !signInConfigured && <script>{`(${workspaceStart})(${JSON.stringify(API)})`}</script>}
      <View />
    </>
  );
}
