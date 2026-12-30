
let cart = [];

// Add an item to the cart
function addToCart(id, name, price) {
    const existingItem = cart.find(item => item.item_id === id);

    if (existingItem) {
        existingItem.quantity++;
    } else {
        cart.push({
            item_id: id,
            name: name,
            price: price,
            quantity: 1
        });
    }

    updateCart();
}

// Increase item quantity
function increaseQuantity(id) {
    const item = cart.find(item => item.item_id === id);

    if (item) {
        item.quantity++;
    }

    updateCart();
}

// Decrease item quantity
function decreaseQuantity(id) {
    const item = cart.find(item => item.item_id === id);

    if (item) {
        item.quantity--;

        if (item.quantity <= 0) {
            cart = cart.filter(product => product.item_id !== id);
        }
    }

    updateCart();
}

// Remove an item
function removeItem(id) {
    cart = cart.filter(item => item.item_id !== id);
    updateCart();
}

// Clear the complete cart
function clearCart() {
    cart = [];
    updateCart();
}

// Update cart display
function updateCart() {
    const cartCount = cart.reduce(
        (total, item) => total + item.quantity, 0
    );

    const cartTotal = cart.reduce(
        (total, item) => total + item.price * item.quantity, 0
    );

    document.getElementById("cart-count").textContent = cartCount;
    document.getElementById("cart-total").textContent = cartTotal;

    const cartItems = document.getElementById("cart-items");
    cartItems.innerHTML = "";

    if (cart.length === 0) {
        cartItems.innerHTML = "<li>Your cart is empty.</li>";
        return;
    }

    cart.forEach(item => {
        const li = document.createElement("li");

        const name = document.createElement("strong");
        name.textContent = item.name;

        const details = document.createElement("p");
        details.textContent =
            `Price: ₹${item.price} | Subtotal: ₹${item.price * item.quantity}`;

        const decreaseButton = document.createElement("button");
        decreaseButton.textContent = "−";
        decreaseButton.onclick = () => decreaseQuantity(item.item_id);

        const quantity = document.createElement("span");
        quantity.textContent = ` ${item.quantity} `;

        const increaseButton = document.createElement("button");
        increaseButton.textContent = "+";
        increaseButton.onclick = () => increaseQuantity(item.item_id);

        const removeButton = document.createElement("button");
        removeButton.textContent = "Remove";
        removeButton.onclick = () => removeItem(item.item_id);

        li.appendChild(name);
        li.appendChild(details);
        li.appendChild(decreaseButton);
        li.appendChild(quantity);
        li.appendChild(increaseButton);
        li.appendChild(document.createElement("br"));
        li.appendChild(removeButton);

        cartItems.appendChild(li);
    });
}

// Place customer order
document.getElementById("checkout-form").addEventListener(
    "submit",
    async function(event) {

        event.preventDefault();

        const message = document.getElementById("order-message");

        if (cart.length === 0) {
            message.textContent = "Please add items to your cart first.";
            return;
        }

        const customerName =
            document.getElementById("customer-name").value.trim();

        const phone =
            document.getElementById("customer-phone").value.trim();

        const email =
            document.getElementById("customer-email").value.trim();

        const orderData = {
            customer_name: customerName,
            phone: phone,
            email: email,
            items: cart.map(item => ({
                item_id: item.item_id,
                quantity: item.quantity
            }))
        };

        const submitButton = this.querySelector(
            'button[type="submit"]'
        );

        submitButton.disabled = true;
        message.textContent = "Placing your order...";

        try {
            const response = await fetch("/place-order", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(orderData)
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.message || "Order failed.");
            }

            message.textContent =
                `${result.message} Your Order ID is #${result.order_id}. Total: ₹${result.total_amount}`;

            message.style.color = "green";

            cart = [];
            updateCart();

            this.reset();

        } catch (error) {
            message.textContent = error.message;
            message.style.color = "red";

        } finally {
            submitButton.disabled = false;
        }
    }
);

// Display initial cart
updateCart();
