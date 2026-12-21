#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>
#include <complex>

namespace py = pybind11;
using c64 = std::complex<double>;

py::array_t<c64> spatial_covariance_cpp(py::array_t<c64, py::array::c_style | py::array::forcecast> rx) {
    auto buf = rx.request();
    if (buf.ndim != 2) throw std::runtime_error("Expected 2D array (n_ant, n_samples)");
    ssize_t n_ant = buf.shape[0];
    ssize_t n_samp = buf.shape[1];
    const auto* ptr = static_cast<const c64*>(buf.ptr);

    py::array_t<c64> rxx({n_ant, n_ant});
    auto* rptr = static_cast<c64*>(rxx.request().ptr);

    double inv_n = 1.0 / static_cast<double>(n_samp);
    for (ssize_t i = 0; i < n_ant; ++i) {
        for (ssize_t j = 0; j < n_ant; ++j) {
            c64 acc(0.0, 0.0);
            const c64* row_i = ptr + i * n_samp;
            const c64* row_j = ptr + j * n_samp;
            for (ssize_t k = 0; k < n_samp; ++k) {
                acc += row_i[k] * std::conj(row_j[k]);
            }
            rptr[i * n_ant + j] = acc * inv_n;
        }
    }
    return rxx;
}

PYBIND11_MODULE(_crpa_cpp, m) {
    m.doc() = "C++17 zero-copy spatial covariance kernel for 4-Element CRPA GNSS Anti-Jamming (Signal Research Lab)";
    m.def("spatial_covariance_cpp", &spatial_covariance_cpp, "Compute (n_ant, n_ant) spatial covariance matrix Rxx in C++17");
}
