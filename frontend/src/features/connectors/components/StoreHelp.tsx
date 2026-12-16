export function StoreHelp({platform}:{platform:string}) {
  const ios=platform==="App Store";
  return <details className="my-3 text-xs leading-5">
    <summary className="font-bold cursor-pointer">Where do I find the application ID?</summary>
    <p className="mt-2">Paste the store link or {ios ? "the digits after ‘id’ in the App Store URL." : "the package name after ‘id=’ in Google Play."}</p>
    <code className="break-all">{ios?"apps.apple.com/us/app/spotify/id324684580":"play.google.com/store/apps/details?id=com.spotify.music"}</code>
    <p>ID: <strong>{ios?"324684580":"com.spotify.music"}</strong> · US store · Up to 500 public reviews, not the full history.</p>
  </details>
}
