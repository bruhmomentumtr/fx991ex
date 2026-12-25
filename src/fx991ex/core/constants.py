"""All 47 Scientific Constants from Casio fx-991EX ClassWiz (CODATA 2018/2022)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PhysicalConstant:
    index: int
    symbol: str
    name_tr: str
    name_en: str
    value: float
    unit: str
    category: str


CONSTANTS: list[PhysicalConstant] = [
    # Universal
    PhysicalConstant(1, "c₀", "Vakumda ışık hızı", "Speed of light in vacuum", 299792458.0, "m/s", "Universal"),
    PhysicalConstant(2, "h", "Planck sabiti", "Planck constant", 6.62607015e-34, "J·s", "Universal"),
    PhysicalConstant(3, "ℏ", "İndirgenmiş Planck sabiti", "Reduced Planck constant", 1.054571817e-34, "J·s", "Universal"),
    PhysicalConstant(4, "G", "Evrensel çekim sabiti", "Newtonian constant of gravitation", 6.67430e-11, "m³/(kg·s²)", "Universal"),
    PhysicalConstant(5, "Z₀", "Vakum karakteristik empedansı", "Characteristic impedance of vacuum", 376.730313668, "Ω", "Universal"),
    # Electromagnetic
    PhysicalConstant(6, "μ₀", "Vakum manyetik geçirgenliği", "Vacuum magnetic permeability", 1.25663706212e-6, "N/A²", "Electromagnetic"),
    PhysicalConstant(7, "ε₀", "Vakum elektriksel geçirgenliği", "Vacuum electric permittivity", 8.8541878128e-12, "F/m", "Electromagnetic"),
    PhysicalConstant(8, "e", "Temel elektrik yükü", "Elementary charge", 1.602176634e-19, "C", "Electromagnetic"),
    PhysicalConstant(9, "Φ₀", "Manyetik akı kuantumu", "Magnetic flux quantum", 2.067833848e-15, "Wb", "Electromagnetic"),
    PhysicalConstant(10, "G₀", "İletkenlik kuantumu", "Conductance quantum", 7.748091729e-5, "S", "Electromagnetic"),
    PhysicalConstant(11, "K_J", "Josephson sabiti", "Josephson constant", 483597.8484e9, "Hz/V", "Electromagnetic"),
    PhysicalConstant(12, "R_K", "von Klitzing sabiti", "von Klitzing constant", 25812.80745, "Ω", "Electromagnetic"),
    PhysicalConstant(13, "μ_B", "Bohr magnetonu", "Bohr magneton", 9.2740100783e-24, "J/T", "Electromagnetic"),
    PhysicalConstant(14, "μ_N", "Nükleer magneton", "Nuclear magneton", 5.0507837461e-27, "J/T", "Electromagnetic"),
    # Atomic & Nuclear
    PhysicalConstant(15, "m_p", "Proton kütlesi", "Proton mass", 1.67262192369e-27, "kg", "Atomic & Nuclear"),
    PhysicalConstant(16, "m_n", "Nötron kütlesi", "Neutron mass", 1.67492749804e-27, "kg", "Atomic & Nuclear"),
    PhysicalConstant(17, "m_e", "Elektron kütlesi", "Electron mass", 9.1093837015e-31, "kg", "Atomic & Nuclear"),
    PhysicalConstant(18, "m_μ", "Müon kütlesi", "Muon mass", 1.883531627e-28, "kg", "Atomic & Nuclear"),
    PhysicalConstant(19, "a₀", "Bohr yarıçapı", "Bohr radius", 5.29177210903e-11, "m", "Atomic & Nuclear"),
    PhysicalConstant(20, "α", "İnce yapı sabiti", "Fine-structure constant", 7.2973525693e-3, "1", "Atomic & Nuclear"),
    PhysicalConstant(21, "r_e", "Klasik elektron yarıçapı", "Classical electron radius", 2.8179403262e-15, "m", "Atomic & Nuclear"),
    PhysicalConstant(22, "λ_C", "Compton dalga boyu", "Compton wavelength", 2.42631023867e-12, "m", "Atomic & Nuclear"),
    PhysicalConstant(23, "γ_p", "Proton jiromanyetik oranı", "Proton gyromagnetic ratio", 2.6752218744e8, "rad/(s·T)", "Atomic & Nuclear"),
    PhysicalConstant(24, "λ_Cp", "Proton Compton dalga boyu", "Proton Compton wavelength", 1.32140985539e-15, "m", "Atomic & Nuclear"),
    PhysicalConstant(25, "λ_Cn", "Nötron Compton dalga boyu", "Neutron Compton wavelength", 1.31959090581e-15, "m", "Atomic & Nuclear"),
    PhysicalConstant(26, "R_∞", "Rydberg sabiti", "Rydberg constant", 10973731.568160, "m⁻¹", "Atomic & Nuclear"),
    PhysicalConstant(27, "μ_p", "Proton manyetik momenti", "Proton magnetic moment", 1.41060679736e-26, "J/T", "Atomic & Nuclear"),
    PhysicalConstant(28, "μ_e", "Elektron manyetik momenti", "Electron magnetic moment", -9.2847647043e-24, "J/T", "Atomic & Nuclear"),
    PhysicalConstant(29, "μ_n", "Nötron manyetik momenti", "Neutron magnetic moment", -9.6623651e-27, "J/T", "Atomic & Nuclear"),
    PhysicalConstant(30, "μ_μ", "Müon manyetik momenti", "Muon magnetic moment", -4.49044830e-26, "J/T", "Atomic & Nuclear"),
    PhysicalConstant(31, "m_d", "Döteron kütlesi", "Deuteron mass", 3.3435837724e-27, "kg", "Atomic & Nuclear"),
    PhysicalConstant(32, "m_α", "Alfa parçacığı kütlesi", "Alpha particle mass", 6.6446573357e-27, "kg", "Atomic & Nuclear"),
    # Physico-Chemical
    PhysicalConstant(33, "u", "Atomik kütle sabiti (Da)", "Atomic mass constant", 1.66053906660e-27, "kg", "Physico-Chemical"),
    PhysicalConstant(34, "F", "Faraday sabiti", "Faraday constant", 96485.33212, "C/mol", "Physico-Chemical"),
    PhysicalConstant(35, "N_A", "Avogadro sayısı", "Avogadro constant", 6.02214076e23, "mol⁻¹", "Physico-Chemical"),
    PhysicalConstant(36, "k", "Boltzmann sabiti", "Boltzmann constant", 1.380649e-23, "J/K", "Physico-Chemical"),
    PhysicalConstant(37, "V_m", "İdeal gaz molar hacmi (STP)", "Molar volume of ideal gas", 22.41396954e-3, "m³/mol", "Physico-Chemical"),
    PhysicalConstant(38, "R", "Molar gaz sabiti", "Molar gas constant", 8.314462618, "J/(mol·K)", "Physico-Chemical"),
    PhysicalConstant(39, "c₁", "Birinci ışınım sabiti", "First radiation constant", 3.741771852e-16, "W·m²", "Physico-Chemical"),
    PhysicalConstant(40, "c₂", "İkinci ışınım sabiti", "Second radiation constant", 1.438776877e-2, "m·K", "Physico-Chemical"),
    PhysicalConstant(41, "σ", "Stefan-Boltzmann sabiti", "Stefan-Boltzmann constant", 5.670374419e-8, "W/(m²·K⁴)", "Physico-Chemical"),
    PhysicalConstant(42, "b", "Wien yer değiştirme sabiti", "Wien displacement law constant", 2.897771955e-3, "m·K", "Physico-Chemical"),
    # Adopted / Mechanics
    PhysicalConstant(43, "g", "Standart yerçekimi ivmesi", "Standard acceleration of gravity", 9.80665, "m/s²", "Adopted"),
    PhysicalConstant(44, "atm", "Standart atmosfer basıncı", "Standard atmosphere", 101325.0, "Pa", "Adopted"),
    PhysicalConstant(45, "t₀", "Celsius sıfır noktası (K)", "Celsius zero point", 273.15, "K", "Adopted"),
    PhysicalConstant(46, "R_K90", "Coulomb sabiti k_e", "Coulomb constant k_e", 8.9875517923e9, "N·m²/C²", "Adopted"),
    PhysicalConstant(47, "eV", "Elektronvolt (Joule)", "Electron volt in Joules", 1.602176634e-19, "J", "Adopted"),
]


def search_constants(query: str) -> list[PhysicalConstant]:
    q = query.strip().lower()
    if not q:
        return CONSTANTS
    return [
        c
        for c in CONSTANTS
        if q in c.symbol.lower()
        or q in c.name_tr.lower()
        or q in c.name_en.lower()
        or q in c.category.lower()
        or q in c.unit.lower()
    ]
