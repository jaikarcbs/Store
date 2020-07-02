
function prepareDocument() {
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

    console.log(csrftoken);
    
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


    // // Javascript to enable link to tab ******************
    // var hash = document.location.hash;
    // var prefix = "tab_";

    // if (hash) {
    //     hash = hash.replace(prefix,'');
    //     var hashPieces = hash.split('?');
    //     activeTab = $('.nav-tabs a[href=' + hashPieces[0] + ']');
    //     activeTab && activeTab.tab('show');
    // } 

    // // Change hash for page-reload
    // $('.nav-tabs a').on('shown', function (e) {
    //     window.location.hash = e.target.hash.replace("#", "#" + prefix);
    // });

    // // **************************************************
    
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

    // jQuery("#review_form").hide();
    // jQuery("#add_review").show();

    // jQuery("#add_review").click(function() {
    //     jQuery("#review_form").show();
    //     jQuery("#add_review").hide();

    // });

    // jQuery("#button-id-cancel_review").click(function() {

    //     jQuery("#review_form").hide();
    //     jQuery("#add_review").show();

    // });

    jQuery(".addtocart").click(function() {

        var product_slug = $(this).data("productslug");
        var vendor_id = $(this).data("vendorid");
        var quantity = $(this).data("quantity");

        addToCart(product_slug, parseInt(vendor_id, 10), parseInt(quantity, 10));

    });


    // jQuery("#id_city").bind("change", function() {
    //     getPreferredVendors($(this).val());
    // });

    jQuery(".removefromcart").click(function() {

        var product_slug = $(this).data("productslug");
        var vendor_id = $(this).data("vendorid");

        removeFromCart(product_slug, parseInt(vendor_id, 10));

    });


    jQuery(".addtocart2").click(function() {

        var product_slug = $(this).data("productslug");
        var vendor_id = $(this).data("vendorid");
        // var quantity =$(this).data("quantity");
        // alert("#id" + vendor_id + "-" + product_slug + "_quantity");
        var quantity = $("#id_" + vendor_id + "-" + product_slug + "-quantity").val();

        // alert(quantity);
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

    // $('.danger').popover({
    //     html: true,
    //     content: function() {
    //         return $('#popover_content_wrapper').html();
    //     }
    // });


    $('input[name="shipping_charges-delivery_option"]:radio').change( function() {

        jQuery.post("/checkout/get_shipping_charges/", {'delivery_option': $(this).val()}, function(response) {

            $('#id_shipping_charges-shipping_charges').val(response.shipping_charges)
            // console.log(response);
        });

    });

    $('input[name="paytype-payment_method"]:radio').change( function() {

        var payment_method= $(this).val();
        var shipping_state=$('#id_paytype-shipping_state').val();
        var delivery_option=$('#id_paytype-delivery_option').val();

        var avail_credit=false;
        if($('#id_paytype-avail_credit').is(":checked")) {
            avail_credit = true;                    
        }

        // if (payment_method === "cod") {
        var params ={'delivery_option': delivery_option , 
            'shipping_state': shipping_state, 
            'avail_credit':avail_credit, 
            'payment_method': payment_method,
        };
        jQuery.post("/checkout/get_cash_on_delivery_charges/", params, function(response) {
            $('#id_paytype-total').val(response.total)
            $('#id_paytype-total_cash_on_delivery_charges').val(response.cash_on_delivery_charges)
            $('#id_paytype-availed_credit_amount').val(response.availed_credit_amount);
            $('#id_paytype-balance_payable_by_payment_method').val(response.balance_payable_by_payment_method);
        });

    });

    $('#id_paytype-avail_credit').change(function() {
        console.log(avail_credit);
        var avail_credit=false;
        if($(this).is(":checked")) {
            avail_credit = true;                    
        }
        
        var shipping_state=$('#id_paytype-shipping_state').val();
        var delivery_option=$('#id_paytype-delivery_option').val();
        var payment_method= $('input[name="paytype-payment_method"]:checked').val();
        
        var params ={'delivery_option': delivery_option , 
            'shipping_state': shipping_state, 
            'avail_credit':avail_credit,
            'payment_method':payment_method,
        };
        jQuery.post("/checkout/get_cash_on_delivery_charges/", params , function(response) {
            $('#id_paytype-total').val(response.total)
            $('#id_paytype-total_cash_on_delivery_charges').val(response.cash_on_delivery_charges)

            $('#id_paytype-availed_credit_amount').val(response.availed_credit_amount);
            $('#id_paytype-balance_payable_by_payment_method').val(response.balance_payable_by_payment_method);
            console.log(response);
        });
    });



    jQuery(".show_category").click(function show_category() {
        var form = document.getElementById('facetednav_form');

        var category_slug=$(this).data("categoryslug");
        var vendor_slug = $(this).data("vendorslug");

        var elements= document.getElementsByName("current_category_slug");
        if (elements && elements.length > 0) {
            elements[0].value = category_slug;
        }
        
        // form.method="GET"
        form.submit();      
    });

    jQuery(".search_product").click(function search_product() {
        var form = document.getElementById('facetednav_form');

        var q = document.getElementById('id_q');

        var elements= document.getElementsByName("search_key_word");
        if (elements && elements.length > 0) {
            elements[0].value = q.value;
        }
        hiddenField = document.createElement("input");
        hiddenField.setAttribute("type", "hidden");
        hiddenField.setAttribute("name", "new_search_request");
        hiddenField.setAttribute("value", "yes");

        form.appendChild(hiddenField);

        form.submit();      
    });


}



function showImage(imgPath) {
    var curImage = document.getElementById('main_image');
    curImage.src = imgPath;
}


function addMessage(text, extra_tags, fadeOutMsg) {
    
    var message=null;

    if ( extra_tags.indexOf("alert-dismissible") > 0) {

        message = $('<li class="' + extra_tags + '"><button type="button" class="close" data-dismiss="alert" aria-label="Close"><span aria-hidden="true">&times;</span></button>' + text + '</li>').hide();
    } else {
        message = $('<li class="' + extra_tags + '">' + text + '</li>').hide();
    }

    $("#messages").append(message);
    message.fadeIn(500);

    if (fadeOutMsg ) {

        setTimeout(function() {
            message.fadeOut(500, function() {
                message.remove();
            });
        }, 3000);
    }
}

function addItemToCart(item) {

    var li_tag = '<li></li>';

}


function getPreferredVendors(city_id){

    jQuery.post("/accounts/vendor/get/", {'city_id' : city_id }, function(response) {

        $("#preferred_vendors").html(response.html);
        // $("#cart_item_count").html(response.cart_item_count);
        // $.each(response.cart_items, function(i,item) {
        //     addItemToCart(item)
        // });
    });

}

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
                // if (response.cart_item_count > 0){
                //     $("#cart_item_count").show();
                // }
                // $.each(response.cart_items, function(i,item) {
                //     addItemToCart(item)
                // });
            });

            $.each(response.messages, function(i, item) {
                addMessage(item.message, item.extra_tags + " alert alert-success alert-dismissible ", true);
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

function removeFromCart(product_slug, vendor_id) {

    var cartitem = {
        product_slug: product_slug,
        vendor_id: vendor_id,
    };

    jQuery.post("/cart/product/remove/", cartitem,
        function(response) {

            jQuery.post("/cart/get/", {}, function(response) {

                $("#mycartdiv").html(response.html);
                $("#cart_item_count").html(response.cart_item_count);
                // $.each(response.cart_items, function(i,item) {
                //     addItemToCart(item)
                // });
            });

            $.each(response.messages, function(i, item) {
                addMessage(item.message, item.extra_tags + " alert alert-success alert-dismissible ",true);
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
                addMessage(item.message, item.extra_tags + " alert alert-success " , true);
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
        slug: jQuery("#id_slug").val(),
        vendor_slug: jQuery("#id_vendor_slug").val()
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


//     $(document).ready(function(){

//       if(window.location.hash != "") {
//           $('a[href="' + window.location.hash + '"]').click()
//       }

// });