import { Navigate, Route, Routes } from "react-router-dom";
import Footer from "./components/Footer";
import Navbar from "./components/Navbar";
import { AuthProvider } from "./context/AuthContext";
import AddPropertyPage from "./pages/AddPropertyPage";
import AdminReviewPage from "./pages/AdminReviewPage";
import AuthPage from "./pages/AuthPage";
import EnquiriesPage from "./pages/EnquiriesPage";
import HomePage from "./pages/HomePage";
import PropertyDetailsPage from "./pages/PropertyDetailsPage";
import SavedPropertiesPage from "./pages/SavedPropertiesPage";
import "./App.css";

/**
 * Root application layout with AuthProvider and client-side routes.
 */
function App() {
  return (
    <AuthProvider>
      <div className="app-shell">
        <Navbar />
        <main className="app-main">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/properties/:id" element={<PropertyDetailsPage />} />
            <Route path="/add-property" element={<AddPropertyPage />} />
            <Route path="/saved" element={<SavedPropertiesPage />} />
            <Route path="/enquiries" element={<EnquiriesPage />} />
            <Route path="/admin" element={<AdminReviewPage />} />
            <Route path="/auth" element={<AuthPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </AuthProvider>
  );
}

export default App;
