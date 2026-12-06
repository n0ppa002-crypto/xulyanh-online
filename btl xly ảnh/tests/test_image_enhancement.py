import unittest

import numpy as np

from image_enhancement import (
    add_noise,
    adjust_contrast,
    apply_gamma,
    mean_filter,
    median_filter,
    quality_metrics,
    run_experiment,
    sobel_edges,
    edge_pratt_fom,
)


class ImageEnhancementTests(unittest.TestCase):
    def setUp(self) -> None:
        self.image = np.tile(np.arange(32, dtype=np.uint8) * 8, (32, 1))

    def test_gamma_below_one_brightens_midtones(self) -> None:
        image = np.array([[64, 128, 192]], dtype=np.uint8)
        enhanced = apply_gamma(image, 0.5)
        self.assertTrue(np.all(enhanced > image))

    def test_contrast_saturates_to_valid_uint8_range(self) -> None:
        image = np.array([[0, 100, 255]], dtype=np.uint8)
        enhanced = adjust_contrast(image, 2, beta=-10)
        np.testing.assert_array_equal(enhanced, np.array([[0, 190, 255]], dtype=np.uint8))

    def test_noise_is_reproducible_with_same_seed(self) -> None:
        first = add_noise(self.image, "gaussian", np.random.default_rng(7), sigma=15)
        second = add_noise(self.image, "gaussian", np.random.default_rng(7), sigma=15)
        np.testing.assert_array_equal(first, second)

    def test_all_supported_noise_types_return_uint8_images(self) -> None:
        for noise_type in ("gaussian", "salt-pepper", "speckle", "poisson", "uniform"):
            noisy = add_noise(
                self.image,
                noise_type,
                np.random.default_rng(3),
                sigma=20,
                salt_pepper_probability=0.05,
            )
            self.assertEqual(noisy.shape, self.image.shape)
            self.assertEqual(noisy.dtype, np.uint8)

    def test_median_filter_reduces_salt_and_pepper_error(self) -> None:
        noisy = add_noise(
            self.image,
            "salt-pepper",
            np.random.default_rng(4),
            salt_pepper_probability=0.15,
        )
        denoised = median_filter(noisy, 3)
        self.assertLess(
            quality_metrics(self.image, denoised)["mse"],
            quality_metrics(self.image, noisy)["mse"],
        )

    def test_mean_filter_reduces_gaussian_error(self) -> None:
        noisy = add_noise(self.image, "gaussian", np.random.default_rng(8), sigma=10)
        denoised = mean_filter(noisy, 3)
        self.assertLess(
            quality_metrics(self.image, denoised)["mse"],
            quality_metrics(self.image, noisy)["mse"],
        )

    def test_quality_metrics_identical_images(self) -> None:
        metrics = quality_metrics(self.image, self.image.copy())
        self.assertEqual(metrics["mse"], 0)
        self.assertEqual(metrics["psnr_db"], float("inf"))
        self.assertAlmostEqual(metrics["ssim"], 1.0, places=6)

    def test_sobel_detects_step_edges(self) -> None:
        step = np.zeros((32, 32), dtype=np.uint8)
        step[:, 16:] = 255
        edges = sobel_edges(step)
        self.assertGreater(int(edges[:, 15:17].max()), 0)
        self.assertEqual(int(edges[:, :10].max()), 0)

    def test_pratt_fom_identical_edges_is_one(self) -> None:
        step = np.zeros((32, 32), dtype=np.uint8)
        step[:, 16:] = 255
        edges = sobel_edges(step)
        self.assertAlmostEqual(edge_pratt_fom(edges, edges), 1.0, places=6)

    def test_experiment_returns_all_required_variants(self) -> None:
        variants = run_experiment(
            self.image,
            noise_type="gaussian",
            seed=1,
            sigma=12,
            salt_pepper_probability=0.05,
            gamma=0.7,
            contrast=1.3,
            kernel_size=3,
        )
        self.assertEqual(
            set(variants),
            {"original", "noisy", "gamma", "contrast", "mean", "median", "gamma_mean", "contrast_median"},
        )
        self.assertTrue(all(variant.shape == self.image.shape for variant in variants.values()))

    def test_filter_rejects_even_kernel(self) -> None:
        with self.assertRaises(ValueError):
            median_filter(self.image, 4)


if __name__ == "__main__":
    unittest.main()
