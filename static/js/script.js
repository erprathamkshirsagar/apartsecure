document.addEventListener("DOMContentLoaded", () => {

    const form = document.getElementById("loginForm");
    const email = document.getElementById("email");
    const password = document.getElementById("password");
    const togglePassword = document.getElementById("togglePassword");
    const remember = document.getElementById("remember");
    const spinner = document.getElementById("spinner");
    const btnText = document.getElementById("btnText");

    // Toggle password
    togglePassword.addEventListener("click", () => {
        password.type = password.type === "password" ? "text" : "password";
        togglePassword.classList.toggle("fa-eye-slash");
    });


    // Message
    document.querySelectorAll('.toast').forEach((toast, index, arr) => {
        if (index !== arr.length - 1) {
            toast.remove();
        }
    });

    // Sidebar
    document.getElementById("menu-toggle").addEventListener("click", function () {
      document.getElementById("sidebar").classList.toggle("active");
    });


    // Load saved data
    if (localStorage.getItem("email")) {
        email.value = localStorage.getItem("email");
        password.value = localStorage.getItem("password");
        remember.checked = true;
    }


    form.addEventListener("submit", e => {
        e.preventDefault();

        let valid = true;

        if (!email.value.includes("@")) {
            email.parentElement.classList.add("error");
            valid = false;
        } else {
            email.parentElement.classList.remove("error");
        }

        if (password.value.length < 6) {
            password.parentElement.classList.add("error");
            valid = false;
        } else {
            password.parentElement.classList.remove("error");
        }

        if (!valid) return;

        btnText.textContent = "Logging in...";
        spinner.style.display = "inline-block";

        if (remember.checked) {
            localStorage.setItem("email", email.value);
            localStorage.setItem("password", password.value);
        } else {
            localStorage.clear();
        }

        setTimeout(() => {
            alert("Login Successful!");
            btnText.textContent = "Login";
            spinner.style.display = "none";
        }, 1500);
    });

});






    navigator.geolocation.getCurrentPosition(function(position) {
        document.getElementById("latitude").value = position.coords.latitude;
        document.getElementById("longitude").value = position.coords.longitude;
    });

        navigator.geolocation.getCurrentPosition(function(position) {

        let lat = position.coords.latitude;
        let lon = position.coords.longitude;

        // Set hidden fields
        document.getElementById("latitude").value = lat;
        document.getElementById("longitude").value = lon;

        // Reverse Geocoding API (OpenStreetMap)
        fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lon}`)
        .then(response => response.json())
        .then(data => {

            // Full address
            document.getElementById("address").value = data.display_name;

            // City detection
            let city = data.address.city || 
                    data.address.town || 
                    data.address.village || "";

            document.getElementById("city").value = city;

        })
        .catch(error => {
            console.log("Error fetching address:", error);
        });

    });



