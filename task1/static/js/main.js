(function () {
  "use strict";

  // -------------------------------------------------------------------------
  // Helpers: CSRF token, Toast notifications, Badge updaters, HTML escaping
  // -------------------------------------------------------------------------
  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) {
      return decodeURIComponent(parts.pop().split(";").shift());
    }
    return "";
  }

  function getCsrfToken() {
    const fromCookie = getCookie("csrftoken");
    if (fromCookie) return fromCookie;
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : "";
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, type = "success") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(8px)";
      setTimeout(() => toast.remove(), 240);
    }, 2600);
  }

  function updateNavCartCount(count) {
    const badge = document.getElementById("nav-cart-count");
    if (badge && typeof count === "number") {
      badge.textContent = String(count);
    }
  }

  function updateNavWishlistCount(count) {
    const badge = document.getElementById("nav-wishlist-count");
    if (badge && typeof count === "number") {
      badge.textContent = String(count);
    }
  }

  function applyCouponSummaryToDom(data) {
    const applyForm = document.getElementById("coupon-apply-form");
    const appliedChip = document.getElementById("coupon-applied-chip");
    const appliedCodeEl = document.getElementById("coupon-applied-code");
    const discountRow = document.getElementById("summary-discount-row");
    const discountCodeEl = document.getElementById("summary-discount-code");
    const discountEl = document.getElementById("summary-discount");
    const totalEl = document.getElementById("summary-total");
    const subtotalEl = document.getElementById("summary-subtotal");

    if (subtotalEl && data.subtotal !== undefined) {
      subtotalEl.textContent = `$${data.subtotal}`;
    }

    const couponCode = data.coupon_code || "";
    const discountVal = Number(data.discount_amount || 0);

    if (couponCode && discountVal > 0) {
      if (applyForm) applyForm.hidden = true;
      if (appliedChip) appliedChip.hidden = false;
      if (appliedCodeEl) appliedCodeEl.textContent = couponCode;
      if (discountRow) discountRow.hidden = false;
      if (discountCodeEl) discountCodeEl.textContent = couponCode;
      if (discountEl) discountEl.textContent = `−$${data.discount_amount}`;
      if (totalEl && data.total_amount !== undefined) {
        totalEl.textContent = `$${data.total_amount}`;
      }
    } else {
      if (applyForm) applyForm.hidden = false;
      if (appliedChip) appliedChip.hidden = true;
      if (discountRow) discountRow.hidden = true;
      if (totalEl) {
        totalEl.textContent = `$${data.total_amount !== undefined ? data.total_amount : data.subtotal}`;
      }
    }
  }

  async function postJson(url, payload) {
    const response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
        "X-Requested-With": "XMLHttpRequest",
      },
      body: JSON.stringify(payload),
    });
    const data = await response.json().catch(() => ({}));
    return { ok: response.ok && data.ok !== false, status: response.status, data };
  }

  // -------------------------------------------------------------------------
  // Main DOM initialization
  // -------------------------------------------------------------------------
  document.addEventListener("DOMContentLoaded", () => {
    // Mobile navbar toggle
    const navToggle = document.getElementById("nav-toggle");
    const primaryNav = document.getElementById("primary-nav");
    if (navToggle && primaryNav) {
      navToggle.addEventListener("click", () => {
        const isOpen = primaryNav.classList.toggle("is-open");
        navToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
      });
    }

    // Dismissible alerts
    document.querySelectorAll(".alert-dismiss").forEach((btn) => {
      btn.addEventListener("click", () => {
        const alert = btn.closest(".alert");
        if (alert) alert.remove();
      });
    });

    // Product detail quantity stepper
    document.querySelectorAll(".detail-purchase .qty-stepper").forEach((stepper) => {
      const input = stepper.querySelector(".qty-input");
      if (!input) return;
      const max = Number(stepper.dataset.max || input.max || 1);

      stepper.querySelectorAll(".js-qty-step").forEach((btn) => {
        btn.addEventListener("click", () => {
          const step = Number(btn.dataset.step || 0);
          const current = Number(input.value || 1);
          input.value = String(Math.min(max, Math.max(1, current + step)));
        });
      });
    });

    // -----------------------------------------------------------------------
    // Amazon / Flipkart-style Product Image Gallery
    // -----------------------------------------------------------------------
    const gallery = document.getElementById("product-gallery");
    if (gallery) {
      const mainImg = document.getElementById("gallery-main-img");
      const counter = document.getElementById("gallery-counter");
      const prevBtn = document.getElementById("gallery-prev");
      const nextBtn = document.getElementById("gallery-next");
      const thumbs = Array.from(gallery.querySelectorAll(".gallery-thumb"));
      let activeIndex = 0;

      const setSlide = (index) => {
        if (!thumbs.length || !mainImg) return;
        activeIndex = (index + thumbs.length) % thumbs.length;
        const target = thumbs[activeIndex];
        mainImg.src = target.dataset.src;
        mainImg.alt = target.dataset.alt || "";
        thumbs.forEach((el, i) => {
          const isCurrent = i === activeIndex;
          el.classList.toggle("is-active", isCurrent);
          el.setAttribute("aria-selected", isCurrent ? "true" : "false");
        });
        if (counter) {
          counter.textContent = `${activeIndex + 1} / ${thumbs.length}`;
        }
      };

      thumbs.forEach((thumb, i) => {
        thumb.addEventListener("click", () => setSlide(i));
        thumb.addEventListener("mouseenter", () => setSlide(i));
      });
      if (prevBtn) prevBtn.addEventListener("click", () => setSlide(activeIndex - 1));
      if (nextBtn) nextBtn.addEventListener("click", () => setSlide(activeIndex + 1));
      gallery.addEventListener("keydown", (event) => {
        if (event.key === "ArrowLeft") setSlide(activeIndex - 1);
        if (event.key === "ArrowRight") setSlide(activeIndex + 1);
      });
    }

    // -----------------------------------------------------------------------
    // Interactive 1-5 Star Rating Picker (Product Detail Review Form)
    // -----------------------------------------------------------------------
    const starPicker = document.getElementById("star-picker");
    if (starPicker) {
      const ratingInput = document.getElementById("id_rating");
      const buttons = Array.from(starPicker.querySelectorAll(".star-pick-btn"));
      let selectedRating = Number(starPicker.dataset.initial || (ratingInput && ratingInput.value) || 0);

      const paintStars = (val) => {
        buttons.forEach((btn) => {
          const starVal = Number(btn.dataset.value);
          btn.classList.toggle("is-filled", starVal <= val);
          btn.setAttribute("aria-checked", starVal === selectedRating ? "true" : "false");
        });
      };

      paintStars(selectedRating);

      buttons.forEach((btn) => {
        const val = Number(btn.dataset.value);
        btn.addEventListener("click", () => {
          selectedRating = val;
          if (ratingInput) ratingInput.value = String(val);
          paintStars(selectedRating);
        });
        btn.addEventListener("mouseenter", () => paintStars(val));
        btn.addEventListener("mouseleave", () => paintStars(selectedRating));
        btn.addEventListener("keydown", (event) => {
          if (event.key === "ArrowRight" || event.key === "ArrowUp") {
            event.preventDefault();
            selectedRating = Math.min(5, (selectedRating || 0) + 1);
            if (ratingInput) ratingInput.value = String(selectedRating);
            paintStars(selectedRating);
            buttons[selectedRating - 1].focus();
          } else if (event.key === "ArrowLeft" || event.key === "ArrowDown") {
            event.preventDefault();
            selectedRating = Math.max(1, (selectedRating || 1) - 1);
            if (ratingInput) ratingInput.value = String(selectedRating);
            paintStars(selectedRating);
            buttons[selectedRating - 1].focus();
          }
        });
      });
    }

    // -----------------------------------------------------------------------
    // Event delegation: Add to Cart across Shop, Detail, Related & Wishlist
    // -----------------------------------------------------------------------
    document.addEventListener("click", async (event) => {
      const btn = event.target.closest(".js-add-to-cart");
      if (!btn || btn.disabled) return;

      const productId = Number(btn.dataset.productId);
      let quantity = Number(btn.dataset.quantity || 1);

      if (btn.dataset.qtyInput) {
        const qtyEl = document.getElementById(btn.dataset.qtyInput);
        if (qtyEl) quantity = Math.max(1, Number(qtyEl.value || 1));
      }

      const originalText = btn.textContent;
      btn.disabled = true;

      try {
        const result = await postJson("/api/cart/add/", {
          product_id: productId,
          quantity,
        });

        if (!result.ok) {
          showToast(result.data.message || "Could not add item to cart.", "error");
          btn.disabled = false;
          return;
        }

        updateNavCartCount(result.data.cart_item_count);
        showToast(result.data.message || "Added to cart!", "success");

        btn.classList.add("btn-added");
        btn.textContent = "Added ✓";
        setTimeout(() => {
          btn.classList.remove("btn-added");
          btn.textContent = originalText;
          btn.disabled = false;
        }, 900);
      } catch (_err) {
        showToast("Network error. Please try again.", "error");
        btn.disabled = false;
      }
    });

    // -----------------------------------------------------------------------
    // Event delegation: Wishlist Heart Toggle across all pages
    // -----------------------------------------------------------------------
    document.addEventListener("click", async (event) => {
      const btn = event.target.closest(".js-wishlist-toggle");
      if (!btn) return;

      const productId = Number(btn.dataset.productId);
      if (!productId) return;

      try {
        const result = await postJson("/api/wishlist/toggle/", {
          product_id: productId,
        });

        if (result.status === 401 && result.data.login_required) {
          const next = encodeURIComponent(window.location.pathname + window.location.search);
          window.location.href = `${result.data.login_url || "/login/"}?next=${next}`;
          return;
        }

        if (!result.ok) {
          showToast(result.data.message || "Could not update wishlist.", "error");
          return;
        }

        updateNavWishlistCount(result.data.wishlist_count);
        showToast(result.data.message || "Wishlist updated.", "success");

        // Sync every heart toggle for this product on the page
        document
          .querySelectorAll(`.wishlist-heart[data-product-id="${productId}"]`)
          .forEach((heart) => {
            heart.classList.toggle("is-active", Boolean(result.data.wishlisted));
            heart.setAttribute("aria-pressed", result.data.wishlisted ? "true" : "false");
            heart.setAttribute(
              "aria-label",
              result.data.wishlisted ? "Remove from wishlist" : "Add to wishlist"
            );
          });

        // On Wishlist page, remove card and switch to empty state if last item
        if (!result.data.wishlisted && btn.dataset.removeCard === "true") {
          const wishlistGrid = document.getElementById("wishlist-grid");
          const emptyState = document.getElementById("wishlist-empty-state");
          const card = wishlistGrid
            ? wishlistGrid.querySelector(`.wishlist-card[data-product-id="${productId}"]`)
            : null;
          if (card) card.remove();
          if (wishlistGrid && wishlistGrid.children.length === 0) {
            wishlistGrid.hidden = true;
            if (emptyState) emptyState.hidden = false;
          }
        }
      } catch (_err) {
        showToast("Network error while updating wishlist.", "error");
      }
    });

    // -----------------------------------------------------------------------
    // Cart page: live update, remove & coupon apply/remove
    // -----------------------------------------------------------------------
    const cartItemsContainer = document.getElementById("cart-items-container");
    if (cartItemsContainer) {
      const toggleEmptyCartIfNeeded = (count) => {
        const content = document.getElementById("cart-content");
        const empty = document.getElementById("cart-empty-state");
        if (count === 0) {
          if (content) content.hidden = true;
          if (empty) empty.hidden = false;
        }
      };

      const updateSummaryDom = (data) => {
        updateNavCartCount(data.cart_item_count);
        const countEl = document.getElementById("summary-item-count");
        if (countEl) countEl.textContent = String(data.cart_item_count);
        applyCouponSummaryToDom(data);
        if (data.coupon_message) {
          showToast(data.coupon_message, "error");
        }
        toggleEmptyCartIfNeeded(data.cart_item_count);
      };

      const sendCartUpdate = async (productId, quantity, inputEl) => {
        try {
          const result = await postJson("/api/cart/update/", {
            product_id: productId,
            quantity,
          });
          if (!result.ok) {
            showToast(result.data.message || "Could not update cart.", "error");
            return;
          }

          if (result.data.item_quantity === 0) {
            const row = cartItemsContainer.querySelector(
              `.cart-item[data-product-id="${productId}"]`
            );
            if (row) row.remove();
          } else {
            if (inputEl) inputEl.value = String(result.data.item_quantity);
            const lineTotalEl = cartItemsContainer.querySelector(
              `.js-line-total[data-product-id="${productId}"]`
            );
            if (lineTotalEl) lineTotalEl.textContent = `$${result.data.line_total}`;
          }

          updateSummaryDom(result.data);
          if (result.data.message) {
            showToast(result.data.message, "success");
          }
        } catch (_err) {
          showToast("Network error while updating cart.", "error");
        }
      };

      cartItemsContainer.addEventListener("click", async (event) => {
        const stepBtn = event.target.closest(".js-cart-step");
        if (stepBtn) {
          const productId = Number(stepBtn.dataset.productId);
          const step = Number(stepBtn.dataset.step || 0);
          const input = cartItemsContainer.querySelector(
            `.js-cart-qty-input[data-product-id="${productId}"]`
          );
          if (!input) return;
          const max = Number(input.max || 999);
          const nextQty = Math.min(max, Math.max(0, Number(input.value || 1) + step));
          await sendCartUpdate(productId, nextQty, input);
          return;
        }

        const removeBtn = event.target.closest(".js-cart-remove");
        if (removeBtn) {
          const productId = Number(removeBtn.dataset.productId);
          try {
            const result = await postJson("/api/cart/remove/", { product_id: productId });
            if (!result.ok) {
              showToast(result.data.message || "Could not remove item.", "error");
              return;
            }
            const row = cartItemsContainer.querySelector(
              `.cart-item[data-product-id="${productId}"]`
            );
            if (row) row.remove();
            updateSummaryDom(result.data);
            showToast(result.data.message || "Item removed.", "success");
          } catch (_err) {
            showToast("Network error while removing item.", "error");
          }
        }
      });

      cartItemsContainer.addEventListener("change", async (event) => {
        const input = event.target.closest(".js-cart-qty-input");
        if (!input) return;
        const productId = Number(input.dataset.productId);
        const qty = Math.max(0, Number(input.value || 1));
        await sendCartUpdate(productId, qty, input);
      });

      // Coupon apply / remove handlers
      const couponForm = document.getElementById("coupon-apply-form");
      const couponInput = document.getElementById("coupon-code-input");
      const couponError = document.getElementById("coupon-error");
      const couponRemoveBtn = document.getElementById("coupon-remove-btn");

      if (couponForm && couponInput) {
        couponForm.addEventListener("submit", async (event) => {
          event.preventDefault();
          const code = couponInput.value.trim();
          if (couponError) {
            couponError.hidden = true;
            couponError.textContent = "";
          }

          try {
            const result = await postJson("/api/coupon/apply/", { code });
            if (!result.ok) {
              const msg = result.data.message || "Invalid coupon code.";
              if (couponError) {
                couponError.textContent = msg;
                couponError.hidden = false;
              }
              showToast(msg, "error");
              return;
            }
            couponInput.value = "";
            applyCouponSummaryToDom(result.data);
            showToast(result.data.message || "Coupon applied!", "success");
          } catch (_err) {
            showToast("Network error while applying coupon.", "error");
          }
        });
      }

      if (couponRemoveBtn) {
        couponRemoveBtn.addEventListener("click", async () => {
          if (couponError) {
            couponError.hidden = true;
            couponError.textContent = "";
          }
          try {
            const result = await postJson("/api/coupon/remove/", {});
            if (!result.ok) {
              showToast("Could not remove coupon.", "error");
              return;
            }
            applyCouponSummaryToDom(result.data);
            showToast(result.data.message || "Coupon removed.", "success");
          } catch (_err) {
            showToast("Network error while removing coupon.", "error");
          }
        });
      }
    }

    // -----------------------------------------------------------------------
    // Shop page live search, category filter pills & sort via /api/products/
    // -----------------------------------------------------------------------
    const filterForm = document.getElementById("catalog-filter-form");
    const productGrid = document.getElementById("product-grid");
    const searchInput = document.getElementById("catalog-search");
    const categoryInput = document.getElementById("catalog-category");
    const sortSelect = document.getElementById("catalog-sort");
    const categoryPills = document.getElementById("category-pills");
    const catalogCount = document.getElementById("catalog-count");

    if (filterForm && productGrid && searchInput && categoryInput && sortSelect) {
      let searchTimer = null;

      const renderStockBadge = (stockQty) => {
        if (stockQty === 0) {
          return '<span class="badge badge-danger">Out of Stock</span>';
        }
        if (stockQty <= 5) {
          return `<span class="badge badge-warning">Only ${stockQty} left</span>`;
        }
        return '<span class="badge badge-success">In Stock</span>';
      };

      const renderRating = (avgRating, reviewCount) => {
        if (reviewCount && reviewCount > 0 && avgRating !== null && avgRating !== undefined) {
          return `<span class="star-glyph" aria-hidden="true">&#9733;</span><strong>${avgRating}</strong><span class="muted">(${reviewCount})</span>`;
        }
        return '<span class="muted">No reviews yet</span>';
      };

      const renderProducts = (products) => {
        if (catalogCount) {
          catalogCount.textContent = `${products.length} product${products.length === 1 ? "" : "s"}`;
        }

        if (!products.length) {
          productGrid.innerHTML = `
            <div class="empty-state grid-full">
              <h2>No products match your search</h2>
              <p>Try a different keyword or select another category.</p>
              <a href="/" class="btn btn-primary">Reset Filters</a>
            </div>
          `;
          return;
        }

        productGrid.innerHTML = products
          .map(
            (p) => `
            <article class="product-card" data-product-id="${p.id}">
              <div class="product-card-media-wrap">
                <a href="${escapeHtml(p.url)}" class="product-card-media">
                  <img src="${escapeHtml(p.image)}" alt="${escapeHtml(p.name)}" loading="lazy">
                </a>
                <button
                  type="button"
                  class="wishlist-heart js-wishlist-toggle ${p.in_wishlist ? "is-active" : ""}"
                  data-product-id="${p.id}"
                  aria-label="${p.in_wishlist ? "Remove from wishlist" : "Add to wishlist"}"
                  aria-pressed="${p.in_wishlist ? "true" : "false"}"
                >
                  <svg width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>
                  </svg>
                </button>
              </div>
              <div class="product-card-body">
                <div class="product-card-top">
                  <span class="category-pill">${escapeHtml(p.category)}</span>
                  ${renderStockBadge(Number(p.stock_qty))}
                </div>
                <h2 class="product-card-title">
                  <a href="${escapeHtml(p.url)}">${escapeHtml(p.name)}</a>
                </h2>
                <div class="rating-summary-line">
                  ${renderRating(p.avg_rating, Number(p.review_count || 0))}
                </div>
                <p class="product-card-price">$${escapeHtml(p.price)}</p>
                <div class="product-card-actions">
                  <a href="${escapeHtml(p.url)}" class="btn btn-outline btn-sm">View Details</a>
                  <button
                    type="button"
                    class="btn btn-primary btn-sm js-add-to-cart"
                    data-product-id="${p.id}"
                    data-quantity="1"
                    ${p.in_stock ? "" : "disabled"}
                  >${p.in_stock ? "Add to Cart" : "Out of Stock"}</button>
                </div>
              </div>
            </article>
          `
          )
          .join("");
      };

      const fetchCatalog = async () => {
        const params = new URLSearchParams();
        const q = searchInput.value.trim();
        const category = categoryInput.value.trim();
        const sort = sortSelect.value;

        if (q) params.set("q", q);
        if (category) params.set("category", category);
        if (sort && sort !== "newest") params.set("sort", sort);

        const qs = params.toString();
        const newUrl = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
        window.history.replaceState({}, "", newUrl);

        try {
          const response = await fetch(`/api/products/${qs ? `?${qs}` : ""}`, {
            headers: { "X-Requested-With": "XMLHttpRequest" },
          });
          if (!response.ok) return;
          const data = await response.json();
          if (data.ok && Array.isArray(data.products)) {
            renderProducts(data.products);
          }
        } catch (_err) {
          // Non-blocking fallback
        }
      };

      filterForm.addEventListener("submit", (event) => {
        event.preventDefault();
        fetchCatalog();
      });

      searchInput.addEventListener("input", () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(fetchCatalog, 260);
      });

      sortSelect.addEventListener("change", fetchCatalog);

      if (categoryPills) {
        categoryPills.addEventListener("click", (event) => {
          const pill = event.target.closest(".pill");
          if (!pill) return;
          event.preventDefault();

          categoryInput.value = pill.dataset.category || "";
          categoryPills.querySelectorAll(".pill").forEach((el) => {
            el.classList.toggle("pill-active", el === pill);
          });
          fetchCatalog();
        });
      }
    }
  });
})();
