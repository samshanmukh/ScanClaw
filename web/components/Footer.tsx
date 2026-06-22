import { ClawMark } from "./Nav";

export default function Footer() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-6 py-12 md:flex-row md:items-center">
        <div className="flex items-center gap-2.5">
          <ClawMark />
          <span className="text-sm font-bold">Scanclaw</span>
          <span className="text-sm text-faint">
            · local-first compliance enforcement on the Dell GB10
          </span>
        </div>
        <div className="flex items-center gap-6 text-sm text-muted">
          <a href="#architecture" className="hover:text-fg">Architecture</a>
          <a href="#demo" className="hover:text-fg">Demo</a>
          <span className="text-faint">Dell × NVIDIA Hackathon</span>
        </div>
      </div>
    </footer>
  );
}
