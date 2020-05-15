// using jQuery
function getCookie(name) {
    var cookieValue = null;
    if (document.cookie && document.cookie != '') {
        var cookies = document.cookie.split(';');
        for (var i = 0; i < cookies.length; i++) {
            var cookie = jQuery.trim(cookies[i]);
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) == (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
var csrftoken = getCookie('csrftoken');


function csrfSafeMethod(method) {
    // these HTTP methods do not require CSRF protection
    return (/^(GET|HEAD|OPTIONS|TRACE)$/.test(method));
}
$.ajaxSetup({
    beforeSend: function(xhr, settings) {
        if (!csrfSafeMethod(settings.type) && !this.crossDomain) {
            xhr.setRequestHeader("X-CSRFToken", csrftoken);
        }
    }
});

function prepareDocument() {


    //code to prepare page here.
    // $.ajaxSetup({
    //   data: {csrfmiddlewaretoken: '{{ csrf_token }}' },
    // });

    jQuery("form#search").submit(function() {
        text = jQuery("#id_q").val();
        if (text == "" || text == "Search") {
            // if empty, pop up alert
            alert("Enter a search term.");
            // halt submission of form
            return false;
        }
    });

    jQuery("#submit_review").click(addProductReview);

    jQuery("#review_form").hide();
    jQuery("#add_review").show();

    jQuery("#add_review").click(function() {
        jQuery("#review_form").show();
        jQuery("#add_review").hide();

    });

    jQuery("#cancel_review").click(function() {

        jQuery("#review_form").hide();
        jQuery("#add_review").show();

    });

    jQuery(".addtocart").click(function() {

        var product_slug = $(this).data("productslug");
        var vendor_id = $(this).data("vendorid");
        var quantity = $(this).data("quantity");

        addToCart(product_slug, parseInt(vendor_id, 10), parseInt(quantity, 10));

    });

    jQuery(".addtocart2").click(function() {

        var product_slug = $(this).data("productslug");
        var vendor_id = $(this).data("vendorid");
        // var quantity =$(this).data("quantity");
        var quantity = $("#id_quantity").val();

        // validate
        // vendor id and qty
        addToCart(product_slug, parseInt(vendor_id, 10), parseInt(quantity, 10));

    });

    jQuery(".addtowishlist").click(function() {

        var product_slug = $(this).data("productslug");
        var vendor_id = $(this).data("vendorid");
        // var quantity =$(this).data("quantity");
        // var quantity=$("#id_quantity").val();

        // validate
        // vendor id and qty
        addToWishlist(product_slug, parseInt(vendor_id, 10));

    });

    $('.danger').popover({
        html: true,
        content: function() {
            return $('#popover_content_wrapper').html();
        }
    });



    // $('#messages').ajaxComplete(function(e, xhr, settings) {
    //     var contentType = xhr.getResponseHeader("Content-Type");

    //     if (contentType == "application/javascript" || contentType == "application/json") {
    //         var json = $.parseJSON(xhr.responseText);

    //         $.each(json.django_messages, function (i, item) {
    //             addMessage(item.message, item.extra_tags);
    //         });
    //     }
    // }).ajaxError(function(e, xhr, settings, exception) {
    //     addMessage("There was an error processing your request, please try again.", "error");
    // });
}

function addMessage(text, extra_tags) {
    var message = $('<li class="' + extra_tags + '">' + text + '</li>').hide();
    $("#messages").append(message);
    message.fadeIn(500);

    setTimeout(function() {
        message.fadeOut(500, function() {
            message.remove();
        });
    }, 3000);
}

function addItemToCart(item) {

    var li_tag = '<li></li>';

}
// toggles visibility of "write review" link
// and the review form.
// function slideToggleReviewForm() {

//     jQuery("#review_form").addClass('visible');
//     jQuery("#add_review").addClass('hidden');

//     jQuery("#review_form").removeClass('hidden');
//     jQuery("#add_review").removeClass('visible');

//     // jQuery("#review_form").slideToggle();
//     // jQuery("#add_review").slideToggle();
// }


function addToCart(product_slug, vendor_id, quantity) {

    var cartitem = {
        product_slug: product_slug,
        vendor_id: vendor_id,
        quantity: quantity,
    };

    jQuery.post("/cart/product/add/", cartitem,
        function(response) {

            jQuery.post("/cart/get/", {}, function(response) {

                $("#mycartdiv").html(response.html);
                $("#cart_item_count").html(response.cart_item_count);
                // $.each(response.cart_items, function(i,item) {
                //     addItemToCart(item)
                // });
            });

            $.each(response.messages, function(i, item) {
                addMessage(item.message, item.extra_tags);
            });

            jQuery("#message").empty();
            // evaluate the "success" parameter
            if (response.success === true) {
                jQuery("#message").append(response.html);
            } else {
                // add the error text to the review_errors div
                jQuery("#message").append(response.html);
            }

        },
        "json");

}


function addToWishlist(product_slug, vendor_id) {

    var wishlist_item = {
        product_slug: product_slug,
        vendor_id: vendor_id,
        // quantity: quantity ,
    };

    jQuery.post("/wishlist/product/add/", wishlist_item,
        function(response) {

            // jQuery.post("/cart/get/", {}, function(response) {

            //     $("#mycartdiv").html(response.html);
            //     $("#cart_item_count").html(response.cart_item_count);
            //     // $.each(response.cart_items, function(i,item) {
            //     //     addItemToCart(item)
            //     // });
            // });

            $.each(response.messages, function(i, item) {
                addMessage(item.message, item.extra_tags);
            });

            jQuery("#message").empty();
            // evaluate the "success" parameter
            if (response.success === true) {
                jQuery("#message").append(response.html);
            } else {
                // add the error text to the review_errors div
                jQuery("#message").append(response.html);
            }

        },
        "json");

}


function addProductReview() {
    // build an object of review data to submit
    var review = {
        title: jQuery("#id_title").val(),
        content: jQuery("#id_content").val(),
        rating: jQuery("#id_rating").val(),
        slug: jQuery("#id_slug").val()
    };
    // make request, process response
    jQuery.post("/review/product/add/", review,
        function(response) {
            jQuery("#review_errors").empty();
            // evaluate the "success" parameter
            if (response.success == "True") {
                // disable the submit button to prevent duplicates
                jQuery("#submit_review").attr('disabled', 'disabled');
                // if this is first review, get rid of "no reviews" text
                jQuery("#no_reviews").empty();
                // add the new review to the reviews section
                jQuery("#reviews").prepend(response.html).slideDown();
                // get the newly added review and style it with color
                new_review = jQuery("#reviews").children(":first");
                new_review.addClass('new_review');
                // hide the review form
                jQuery("#review_form").hide();
            } else {
                // add the error text to the review_errors div
                jQuery("#review_errors").append(response.html);
            }
        }, "json");
}

jQuery(document).ready(prepareDocument);