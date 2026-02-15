import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Bracket from './pages/Bracket';
import MLBracket from './pages/MLBracket';
import './App.css';

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/bracket" element={<Bracket />} />
          <Route path="/ml-bracket" element={<MLBracket />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
