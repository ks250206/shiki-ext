#ifndef SHIKI_MLIP_H
#define SHIKI_MLIP_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Shiki MLIP C ABI v1 (matches `matlib.atomistic.mlip`).
 *
 * Units:
 *   - coordinates, cell: Angstrom (A)
 *   - energy: eV
 *   - forces: eV / A
 *   - Cauchy stress: eV / A^3, positive in tension (pressure = -trace(stress)/3)
 *
 * Output buffer layout (`n_out == 1 + 3 * n_atoms + 9`):
 *   out[0]                 = potential energy (eV)
 *   out[1 .. 1 + 3*N]      = atomic forces [fx0, fy0, fz0, ...] (eV/A)
 *   out[1 + 3*N .. 10+3*N] = row-major 3x3 Cauchy stress [sxx, sxy, ..., szz] (eV/A^3)
 *
 * Return 0 on success, non-zero error code otherwise.
 */
int shiki_mlip_create(const double *params, size_t n_params,
                      int64_t *handle_out, size_t n_handle);

int shiki_mlip_eval(int64_t handle,
                    const int64_t *numbers, size_t n_atoms,
                    const double *coords, size_t n_coords,
                    const double *cell, size_t n_cell,
                    const int64_t *pbc, size_t n_pbc,
                    int64_t want_stress,
                    double *out, size_t n_out);

int shiki_mlip_free(int64_t handle);

#ifdef __cplusplus
}
#endif

#endif /* SHIKI_MLIP_H */
