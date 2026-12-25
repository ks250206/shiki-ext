#include "shiki_mlip.h"

#include <math.h>
#include <stdlib.h>

typedef struct {
    double epsilon;
    double sigma;
    double cutoff;
    int shifted;
} LjModel;

int shiki_mlip_create(const double *params, size_t n_params,
                      int64_t *handle_out, size_t n_handle) {
    if (!params || n_params < 3 || !handle_out || n_handle < 1) {
        return 1;
    }
    if (!(isfinite(params[0]) && params[0] > 0.0 && isfinite(params[1]) && params[1] > 0.0 && isfinite(params[2]) && params[2] > 0.0)) {
        return 2;
    }
    LjModel *m = (LjModel *)malloc(sizeof(LjModel));
    if (!m) {
        return 3;
    }
    m->epsilon = params[0];
    m->sigma = params[1];
    m->cutoff = params[2];
    m->shifted = (n_params >= 4 && params[3] != 0.0) ? 1 : 0;
    handle_out[0] = (int64_t)(uintptr_t)m;
    return 0;
}

int shiki_mlip_free(int64_t handle) {
    if (handle != 0) {
        free((void *)(uintptr_t)handle);
    }
    return 0;
}

static int invert_rows(const double c[9], double inv[9], double *vol_out) {
    double ax = c[0], ay = c[1], az = c[2];
    double bx = c[3], by = c[4], bz = c[5];
    double cx = c[6], cy = c[7], cz = c[8];
    double det = ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx);
    if (!isfinite(det) || fabs(det) < 1e-15) {
        return 0;
    }
    *vol_out = fabs(det);
    double id = 1.0 / det;
    inv[0] = (by * cz - bz * cy) * id;
    inv[1] = (bz * cx - bx * cz) * id;
    inv[2] = (bx * cy - by * cx) * id;
    inv[3] = (cy * az - cz * ay) * id;
    inv[4] = (cz * ax - cx * az) * id;
    inv[5] = (cx * ay - cy * ax) * id;
    inv[6] = (ay * bz - az * by) * id;
    inv[7] = (az * bx - ax * bz) * id;
    inv[8] = (ax * by - ay * bx) * id;
    return 1;
}

int shiki_mlip_eval(int64_t handle,
                    const int64_t *numbers, size_t n_atoms,
                    const double *coords, size_t n_coords,
                    const double *cell, size_t n_cell,
                    const int64_t *pbc, size_t n_pbc,
                    int64_t want_stress,
                    double *out, size_t n_out) {
    (void)numbers;
    if (handle == 0 || !cell || !pbc || !out || (n_atoms > 0 && !coords)) {
        return 1;
    }
    if (n_coords != 3 * n_atoms || n_cell != 9 || n_pbc != 3 || n_out != 1 + 3 * n_atoms + 9) {
        return 2;
    }
    for (size_t k = 0; k < n_out; ++k) {
        out[k] = 0.0;
    }
    for (size_t k = 0; k < n_coords; ++k) {
        if (!isfinite(coords[k])) {
            return 4;
        }
    }
    for (size_t k = 0; k < 9; ++k) {
        if (!isfinite(cell[k])) {
            return 4;
        }
    }
    if (n_atoms == 0) {
        return 0;
    }
    const LjModel *m = (const LjModel *)(uintptr_t)handle;

    int any_pbc = (pbc[0] != 0 || pbc[1] != 0 || pbc[2] != 0);
    double inv[9] = {0};
    double volume = 0.0;
    int has_cell = invert_rows(cell, inv, &volume);
    if ((any_pbc || want_stress) && !has_cell) {
        return 3;
    }

    double rc = m->cutoff;
    double rc2 = rc * rc;
    double sr_cut = m->sigma / rc;
    double sr_cut6 = sr_cut * sr_cut * sr_cut * sr_cut * sr_cut * sr_cut;
    double shift_e = m->shifted ? (4.0 * m->epsilon * (sr_cut6 * sr_cut6 - sr_cut6)) : 0.0;

    // Periodic image bounds along each periodic axis.
    // `inv` stores reciprocal vectors a*, b*, c* as rows (`inv[3*a + 0..2]`).
    int nimg[3] = {0, 0, 0};
    if (any_pbc) {
        for (int a = 0; a < 3; ++a) {
            if (pbc[a] != 0) {
                double rx = inv[3 * a], ry = inv[3 * a + 1], rz = inv[3 * a + 2];
                double rnorm = sqrt(rx * rx + ry * ry + rz * rz);
                double span = ceil(rc * rnorm);
                if (!isfinite(span) || span > 1000.0) {
                    return 5;
                }
                int k = (int)span + 1;
                nimg[a] = (k < 1) ? 1 : k;
            }
        }
    }

    double energy = 0.0;
    double *forces = out + 1;
    double *stress = out + 1 + 3 * n_atoms;

    for (size_t i = 0; i < n_atoms; ++i) {
        double xi = coords[3 * i], yi = coords[3 * i + 1], zi = coords[3 * i + 2];
        for (size_t j = i; j < n_atoms; ++j) {
            double base_dx = coords[3 * j] - xi;
            double base_dy = coords[3 * j + 1] - yi;
            double base_dz = coords[3 * j + 2] - zi;
            if (any_pbc && i != j) {
                // Wrap pairwise displacement into [-0.5, 0.5) along periodic axes using reciprocal rows a*, b*, c*.
                double f0 = base_dx * inv[0] + base_dy * inv[1] + base_dz * inv[2];
                double f1 = base_dx * inv[3] + base_dy * inv[4] + base_dz * inv[5];
                double f2 = base_dx * inv[6] + base_dy * inv[7] + base_dz * inv[8];
                double s0 = (pbc[0] != 0) ? -round(f0) : 0.0;
                double s1 = (pbc[1] != 0) ? -round(f1) : 0.0;
                double s2 = (pbc[2] != 0) ? -round(f2) : 0.0;
                base_dx += s0 * cell[0] + s1 * cell[3] + s2 * cell[6];
                base_dy += s0 * cell[1] + s1 * cell[4] + s2 * cell[7];
                base_dz += s0 * cell[2] + s1 * cell[5] + s2 * cell[8];
            }
            for (int na = -nimg[0]; na <= nimg[0]; ++na) {
                for (int nb = -nimg[1]; nb <= nimg[1]; ++nb) {
                    for (int nc = -nimg[2]; nc <= nimg[2]; ++nc) {
                        if (i == j && na == 0 && nb == 0 && nc == 0) {
                            continue;
                        }
                        if (i == j && (na < 0 || (na == 0 && (nb < 0 || (nb == 0 && nc < 0))))) {
                            continue;
                        }
                        double sx = na * cell[0] + nb * cell[3] + nc * cell[6];
                        double sy = na * cell[1] + nb * cell[4] + nc * cell[7];
                        double sz = na * cell[2] + nb * cell[5] + nc * cell[8];
                        double dx = base_dx + sx;
                        double dy = base_dy + sy;
                        double dz = base_dz + sz;
                        double r2 = dx * dx + dy * dy + dz * dz;
                        if (r2 < 1e-24) {
                            return 6;
                        }
                        if (r2 >= rc2) {
                            continue;
                        }
                        double inv_r2 = 1.0 / r2;
                        double sr2 = (m->sigma * m->sigma) * inv_r2;
                        double sr6 = sr2 * sr2 * sr2;
                        double sr12 = sr6 * sr6;
                        double eij = 4.0 * m->epsilon * (sr12 - sr6) - shift_e;
                        double dphi_dr_over_r = -24.0 * m->epsilon * (2.0 * sr12 - sr6) * inv_r2;
                        energy += eij;
                        // Force on i due to j: f_i = +dphi/dr * (r_j - r_i)/r
                        double fx = dphi_dr_over_r * dx;
                        double fy = dphi_dr_over_r * dy;
                        double fz = dphi_dr_over_r * dz;
                        if (i != j) {
                            forces[3 * i]     += fx;
                            forces[3 * i + 1] += fy;
                            forces[3 * i + 2] += fz;
                            forces[3 * j]     -= fx;
                            forces[3 * j + 1] -= fy;
                            forces[3 * j + 2] -= fz;
                        }
                        if (want_stress) {
                            // Cauchy stress positive in tension: sigma = (1/V) sum_{pairs} (dphi/dr / r) (r_ij \otimes r_ij)
                            double dr[3] = {dx, dy, dz};
                            for (int a = 0; a < 3; ++a) {
                                for (int b = 0; b < 3; ++b) {
                                    stress[3 * a + b] += (dphi_dr_over_r * dr[a] * dr[b]) / volume;
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    out[0] = energy;
    return 0;
}
