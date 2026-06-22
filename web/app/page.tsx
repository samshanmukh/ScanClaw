import Nav from "@/components/Nav";
import Hero from "@/components/Hero";
import Problem from "@/components/Problem";
import Gap from "@/components/Gap";
import Solution from "@/components/Solution";
import Architecture from "@/components/Architecture";
import LocalFirst from "@/components/LocalFirst";
import LiveDemo from "@/components/LiveDemo";
import BusinessValue from "@/components/BusinessValue";
import Roadmap from "@/components/Roadmap";
import Footer from "@/components/Footer";

export default function Home() {
  return (
    <main className="relative">
      <Nav />
      <Hero />
      <Problem />
      <Gap />
      <Solution />
      <Architecture />
      <LocalFirst />
      <LiveDemo />
      <BusinessValue />
      <Roadmap />
      <Footer />
    </main>
  );
}
