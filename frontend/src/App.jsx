import { BrowserRouter, Routes, Route } from "react-router-dom";
import Dictionary from "./pages/Dictionary/Dictionary";
import Navbar from "./components/Navbar/Navbar";
import ProtectedRoute from "./components/ProtectedRoute/ProtectedRoute";

import Landing from "./pages/Landing/Landing";
import Recognition from "./pages/Recognition/Recognition";
import History from "./pages/History/History";
import About from "./pages/About/About";
import Login from "./pages/Auth/Login";
import Signup from "./pages/Auth/Signup";
import Settings from "./pages/Settings/Settings";
function App() {
  return (
    <BrowserRouter>
      <Navbar />

      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/about" element={<About />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route path="/dictionary" element={<Dictionary />} />
        <Route
          path="/settings"
          element={
            <ProtectedRoute>
              <Settings />
            </ProtectedRoute>
          }
        />
        <Route
          path="/recognition"
          element={
            <ProtectedRoute>
              <Recognition />
            </ProtectedRoute>
          }
        />

        <Route
          path="/history"
          element={
            <ProtectedRoute>
              <History />
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;