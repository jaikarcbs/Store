        var search_form = $('form#search');
        var form_search = search_form.find('input[name=q]');
        var form_search_in = search_form.find('input[name=di]');
        form_search_in.val("");
        var options = {
            url: "{{ site_url }}/autosuggest/",

            // url: function (q) {
            //     if (q !== "") {
            //         return "{{ site_url }}/autosuggest/?q=" + q;
            //     } else {
            //         return "{{ site_url }}/autosuggest/?q=";
            //     }
            // },

            ajaxSettings: {
                dataType: "json",
                method: "POST",
                data: {
                    "contextUri": "/",
                    "marketPlaceId": "example-store"
                }
            },

            preparePostData: function (data) {
                data.q = $(form_search).val();
                return data;
            },

            listLocation: "suggestions",

            requestDelay: 300,


            getValue: "term",

            template: {
                type: "description",
                fields: {
                    description: "category",
                    link: "url"
                }
            },

            list: {
                maxNumberOfElements: 10,
                match: {
                    enabled: false
                },
                sort: {
                    enabled: false
                },
                showAnimation: {
                    type: "slide", //normal|slide|fade
                    time: 300,
                    callback: function () {
                    }
                },

                hideAnimation: {
                    type: "slide", //normal|slide|fade
                    time: 300,
                    callback: function () {
                    }
                },

                onSelectItemEvent: function () {
                    var cat = form_search.getSelectedItemData().category;
                    form_search_in.val(cat);
                },

                onKeyEnterEvent: function () {
                    search_form.submit()
                }
            },

            theme: "square",

            adjustWidth: false
        };

        $(form_search).easyAutocomplete(options);

          //your code here
        $(".vertical-menu h3").click(function () {
            //slide up all the link lists
            $(".vertical-menu ul ul").slideUp();
            $('.plus',this).html('+');
            //slide down the link list below the h3 clicked - only if its closed
            if (!$(this).next().is(":visible")) {
                $(this).next().slideDown();
                //$(this).remove("span").append('<span class="minus">-</span>');
                $('.plus').html('+');
                $('.plus',this).html('-');
            }
        });
        $(".sub-vertical h4").click(function () {
            //slide up all the link lists
            console.log("dfjhsd")
            $(".sub-vertical ul").slideUp();
            console.log("dfjhsddsfsd")
            $('.plus',this).html('+');
            //slide down the link list below the h3 clicked - only if its closed
            if (!$(this).next().is(":visible")) {
                $(this).next().slideDown();
                //$(this).remove("span").append('<span class="minus">-</span>');
                $('.plus').html('+');
                $('.plus',this).html('-');
            }
        });
       

        var dialog = $('#subscribeModal');
        var re_email = new RegExp(/^(("[\w-\s]+")|([\w-]+(?:\.[\w-]+)*)|("[\w-\s]+")([\w-]+(?:\.[\w-]+)*))(@((?:[\w-]+\.)*\w[\w-]{0,66})\.([a-z]{2,6}(?:\.[a-z]{2})?)$)|(@\[?((25[0-5]\.|2[0-4][0-9]\.|1[0-9]{2}\.|[0-9]{1,2}\.))((25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\.){2}(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\]?$)/i);
        var elEmail = $('#subscribe_email');
        var subscribe_form = $('#subscribe-form');

        elEmail.on('focusin', function () {
            $(this).siblings('.fld-lbl-placehold').addClass('fld-lbl-response');
            $(this).css({
                'border-bottom': "1px solid #474747",
                'box-shadow': "0px 1px 0px #e0e0e0"
            });
        }).on('focusout', function () {
            if ($.trim($(this).val()).length < 1) {
                $(this).siblings('.fld-lbl-placehold').removeClass('fld-lbl-response');
                $(this).css({
                    'border-bottom': "1px solid #e0e0e0",
                    'box-shadow': 'none'
                });
            }
        });

        elEmail.on('input', function () {
            if ($(this).hasClass('form-fld-error')) {
                $(this).removeClass('form-fld-error');
                $(this).siblings('.msg-error').remove();
            }
        });

        subscribe_form.on('submit', function (e) {
            e.preventDefault();
            var loader = $('.loader.inline-loader');
            loader.removeClass('hidden');
            if (!re_email.test(elEmail.val())) {
                if (!elEmail.parents('.form-input-div').find('span').hasClass('msg-error')) {
                    elEmail.addClass('form-fld-error');
                    elEmail.parents('.form-input-div').append("<span class='msg-error'><span>Please enter valid Email ID</span></span>");
                }
                loader.addClass('hidden');
            } else {
                let options = {
                    success: function (responseText, statusText, xhr, myform) {
                        // let resp = $.parseJSON(responseText);
                        loader.addClass('hidden');
                        $('.fldSet1').hide();
                        subscribe_form.parent('div').html("<div class=''><h4>You have been successfully Subscribed.</h4></div>");
                        loader.addClass('hidden');
                    },
                    error: function (resp) {
                        var errors = JSON.parse(resp.responseText);
                        for (var error in errors) {
                            if ($('#subscribe_' + error).hasClass('form-fld-error')) {
                                //
                            } else {
                                var id = '#subscribe_' + error;
                                if (!$(id).parents('.form-input-div').find('span').hasClass('msg-error')) {
                                    $(id).addClass('form-fld-error');
                                    $(id).parents('.form-input-div').append("<span class='msg-error'><span>" + errors[error] + "</span></span>");
                                }
                            }
                        }
                        loader.addClass('hidden');
                    }
                };
                $(this).ajaxSubmit(options);

            }
        });

        $('a.d-footer-link-text.subscribe').bind('click', function (e) {
            e.preventDefault();
            dialog.modal('show');   // <-- open the dialog
        });


        function titleCase(str) {
            // make the string lowercase
            var a = str.toLowerCase();
            // split up the string into an array
            a = a.split(" ");
            // map over the array and capitalize the first letter. create new array
            var x = a.map(function (y) {
                // create array with each char as an index
                var z = y.split("");
                // capitalize the first character
                var capFirst = z[0].toUpperCase();
                // replace the first character with the capitalized one
                z.splice(0, 1, capFirst);
                // join the array back into a string
                z = z.join();
                // remove the commas
                var re = /,/gi;
                z = z.replace(re, "");
                return z;
            });
            // form a new string
            x = x.join(" ");
            return x.replace('-', ' ');
        }

        $(document).ready(function () {
            $('.slider1').slick({
                dots: false,
                infinite: false,
                speed: 300,
                slidesToShow: 4,
                slidesToScroll: 4,
                responsive: [
                    {
                        breakpoint: 992,
                        settings: {
                            slidesToShow: 3,
                            slidesToScroll: 3,
                            infinite: true,
                            dots: false,
                            speed: 300,
                            arrows: false,
                            autoplay: true,
                            autoplaySpeed: 2000
                        }
                    },
                    {
                        breakpoint: 600,
                        settings: {
                            slidesToShow: 2,
                            slidesToScroll: 2,
                            infinite: true,
                            dots: false,
                            speed: 300,
                            arrows: false,
                            autoplay: true,
                            autoplaySpeed: 2000
                        }
                    },
                    {
                        breakpoint: 480,
                        settings: {
                            slidesToShow: 1,
                            slidesToScroll: 1,
                            infinite: true,
                            dots: false,
                            speed: 300,
                            arrows: false,
                            autoplay: true,
                            autoplaySpeed: 2000
                        }
                    }
                ]
            });
        });
  
        $(document).ready(function () {
            $('.vendor-slider').slick({
                dots: false,
                infinite: true,
                speed: 300,
                slidesToShow: 3,
                slidesToScroll: 3,
                arrows: false,
                autoplay: true,
                autoplaySpeed: 2000,
                responsive: [
                    {
                        breakpoint: 600,
                        settings: {
                            slidesToShow: 2,
                            slidesToScroll: 2,
                            infinite: true,
                            dots: false,
                            speed: 300,
                            arrows: false,
                            autoplay: true,
                            autoplaySpeed: 2000
                        }
                    },
                    {
                        breakpoint: 480,
                        settings: {
                            slidesToShow: 1,
                            slidesToScroll: 1,
                            infinite: true,
                            dots: false,
                            speed: 300,
                            arrows: false,
                            autoplay: true,
                            autoplaySpeed: 2000
                        }
                    }
                ]
            });
        });
  
        $(document).on({
            load: function () {
                if (!this.complete || (!$.browser.msie && (typeof this.naturalWidth === "undefined" ||
                    this.naturalWidth === 0))) {
                    loadDefaultImage();
                }
                return true;
            },
            error: function () {
                loadDefaultImage();
            }
        }, "img");

        function loadDefaultImage() {
            $('img').on({
                error: function () {
                    this.onerror = null;
                    this.src = "/static/dist/images/no-image.png";
                    return true;
                }
            });
        }

        $(document).ready(function () {
            var elBody = $('body'),
                nav_flyout_shopAll = $('#nav-flyout-shopAll'),
                shopLink_catBtn = $('#nav-link-shopall, .nav-shopbycat-btn'),
                bannerCarousel = $('#baner-carousel'),
                elItem = $('.nav-flyout-content .nav-item'),
                navSubcats = $('.nav-subcats'),
                filt = $('div.filter_menu_aria'),
                anim_filt = $('.animated_menu_aria'),
                facetedProducts = $('#facetednav_products'),
                filterButton = $('.filter_button'),
                facetednavForm = $('#facetednav_form'),
                htmlBody = $('html,body'),
                hideTimer;

            loadDefaultImage();

            $('#slide-submenu').on('click', function () {
                $(this).closest('.list-group').fadeOut('slow', function () {
                    //$('.mini-submenu').fadeIn();
                });
            });

            $('.mini-submenu').on('click', function () {
                $(this).next('.list-group').toggle('slow');
                //$('.mini-submenu').hide();
            });

            filterButton.on('click', function () {
                if (filt.hasClass('hidden-xs')) { //&& anim_filt.hasClass('hidden')) {
                    filt.removeClass('hidden-xs');
                    filt.addClass('filter_extra_css');
                    //anim_filt.removeClass('hidden');
                    filterButton.removeClass('visible-xs');
                    facetedProducts.addClass('hidden-xs');
                    htmlBody.animate({
                            scrollTop: filt.offset().top
                        },
                        'slow');
                    $('footer').addClass('hidden');
                } else {
                    filt.addClass('hidden-xs');
                    filt.removeClass('filter_extra_css');
                    //anim_filt.addClass('hidden');
                    facetedProducts.removeClass('hidden-xs');
                    filterButton.addClass('visible-xs');
                    $('footer').removeClass('hidden');
                }
            });

            $('.button_apply').on('click', function () {
                filt.addClass('hidden-xs');
                filt.removeClass('filter_extra_css');
                //anim_filt.addClass('hidden');
                facetedProducts.removeClass('hidden-xs');
                filterButton.addClass('visible-xs');
                htmlBody.animate({
                        scrollTop: facetednavForm.offset().top
                    },
                    'fast');
                $('footer').removeClass('hidden');
            });

            $('.button_cancel').on('click', function () {
                filt.addClass('hidden-xs');
                filt.removeClass('filter_extra_css');
                //anim_filt.addClass('hidden');
                facetedProducts.removeClass('hidden-xs');
                filterButton.addClass('visible-xs');
                htmlBody.animate({
                        scrollTop: facetednavForm.offset().top
                    },
                    'fast');
                $('footer').removeClass('hidden');
            });

            if ($('#navcity').children().length < 1) {
                $('.search_bar_div').addClass('exp_width');
            }
            $('.vendor-logos-slide').slick({
                lazyLoad: 'ondemand',
                slidesToShow: 6,
                centerMode: false,
                slidesToScroll: 1
            });
            $('.brand-logos-slide').slick({
                lazyLoad: 'ondemand',
                slidesToShow: 7,
                centerMode: false,
                slidesToScroll: 1
            });
            $('.slider').slick({
                infinite: false,
                speed: 600,
                slidesToShow: 5,
                slidesToScroll: 3,
                responsive: [
                    {
                        breakpoint: 1024,
                        settings: {
                            slidesToShow: 4,
                            slidesToScroll: 3,
                            infinite: true,
                            dots: true
                        }
                    },
                    {
                        breakpoint: 800,
                        settings: {
                            slidesToShow: 3,
                            slidesToScroll: 2
                        }
                    },
                    {
                        breakpoint: 680,
                        settings: {
                            slidesToShow: 2,
                            slidesToScroll: 1
                        }
                    },
                    {
                        breakpoint: 480,
                        settings: {
                            slidesToShow: 1,
                            slidesToScroll: 1
                        }
                    }
                    // You can unslick at a given breakpoint now by adding:
                    // settings: "unslick"
                    // instead of a settings object
                ]
            });

            $('.autoplay-1').slick({
                // dots:true,

                autoplay: true,
                autoplaySpeed: 5000,
            });
            $('.autoplay_main_banner').slick({
                dots: true,
                autoplay: true,
                autoplaySpeed: 4000,
                prevArrow: null,
                nextArrow: null
            });
            $('.autoplay_side_banner').slick({
                autoplay: true,
                autoplaySpeed: 4500,
            });

            $('.dropdown').hover(function () {
                $('.dropdown-menu', this).not('.in .dropdown-menu').stop(true, true).delay(333).slideDown('fast');
                $(this).toggleClass('open');
                nav_flyout_shopAll.hide('fast');
            }, function () {
                $('.dropdown-menu', this).not('.in .dropdown-menu').stop(true, true).slideUp('fast');
                $(this).toggleClass('open');
                nav_flyout_shopAll.hide();
            });
            bannerCarousel.carousel({
                interval: 10000
            });
            var elDetTxt = $('#detail-text');
            elDetTxt.html($('#vendor-content-0').html());
            $('[id^=vendor-selector-]').click(function () {
                var id = this.id.substr(this.id.lastIndexOf("-") + 1);
                id = parseInt(id);
                bannerCarousel.carousel(id);
            });
            bannerCarousel.on('slid.bs.carousel', function () {
                var id = bannerCarousel.find('.item.active').index();
                elDetTxt.html($('#vendor-content-' + id).html());
            });
            shopLink_catBtn.mouseover(function () {
                clearTimeout(hideTimer);
                hideTimer = setTimeout(showShopall(this), 666);
            });

            function showShopall(e) {
                var top = 50 + $(window).scrollTop();
                var x = $(e).offset();
                var elArrow = $('.nav-arrow');
                if (e.id === 'nav-link-shopall') {
                    //elArrow.css({
                    //    'left': x.left + 'px'
                    //});
                    nav_flyout_shopAll.stop(true, true).delay(333).show(333).css({
                        'top': top + 'px',
                        'left': x.left + 'px'
                    });
                } else {
                    //elArrow.css({
                    //    'left': x.left + 'px'
                    //});
                    top += 45;
                    nav_flyout_shopAll.stop(true, true).delay(333).show(333).css({
                        'top': top + 'px',
                        'left': x.left + 'px'
                    });
                }
            }

            shopLink_catBtn.mouseout(function () {
                hideTimer = setTimeout(hideShopall, 333);
            });
            nav_flyout_shopAll.mouseover(function () {
                clearTimeout(hideTimer);
                $(this).show();
            });
            nav_flyout_shopAll.mouseout(function () {
                hideTimer = setTimeout(hideShopall, 333);
            });

            function hideShopall() {
                elItem.parent().children('.nav-active').removeClass('nav-active');
                navSubcats.hide();
                $('.nav-subcats .nav-subcat').each(function () {
                    $(this).hide();
                });
                nav_flyout_shopAll.hide();
            }

            elItem.mouseover(function () {
                var index = elItem.index($(this));
                if (elItem.hasClass('nav-active')) {
                    var prev = $(this).parent().children('.nav-active').index();
                    $(this).parent().children('.nav-active').removeClass('nav-active');
                    navSubcats.find('.nav-subcat:eq(' + prev + ')').hide();
                    if (index !== prev) {
                        navSubcats.show();
                        $(this).addClass('nav-active');
                        navSubcats.find('.nav-subcat:eq(' + index + ')').show().css({'display': 'inline-block'});
                    } else {
                        navSubcats.show();
                        $(this).addClass('nav-active');
                        navSubcats.find('.nav-subcat:eq(' + index + ')').show().css({'display': 'inline-block'});
                    }
                } else {
                    $(this).addClass('nav-active');
                    navSubcats.show();
                    navSubcats.find('.nav-subcat:eq(' + index + ')').show().css({'display': 'inline-block'});
                }
            });
                $('.clk_FormReq').on('click', function (e) {
                    e.preventDefault();
                    var ele_id = this.id.toString();
                    //alert(this.id);
                    if ((ele_id === "login" && !elBody.children('.loginSignup-login').length) || (ele_id === "signup" && !elBody.children('.loginSignup-signup').length)) {
                        $.ajax({
                            type: "GET",
                            url: ele_id === "login" ? "{% url 'login' %}" : "{% url 'register' %}",
                            data: {"req_type": ele_id},
                            success: function (data) {
                                elBody.hasClass('model-visible') ? elBody.addClass('') : elBody.addClass('model-visible');
                                if (ele_id === "login") {
                                    elBody.append($(data));
                                    switch_form(ele_id);
                                } else if (ele_id === "signup") {
                                    elBody.append($(data));
                                    switch_form(ele_id);
                                }
                            }
                        });
                    } else {
                        switch_form(ele_id);
                    }
                });

            function switch_form(ele_id) {
                if (ele_id === "login" && elBody.children('.loginSignup-login').length) {
                    elBody.children('.loginSignup-login').show();
                    elBody.children('.loginSignup-signup').length ? elBody.children('.loginSignup-signup').hide() : null;
                }
                if (ele_id === "signup" && elBody.children('.loginSignup-signup').length) {
                    elBody.children('.loginSignup-signup').show();
                    elBody.children('.loginSignup-login').length ? elBody.children('.loginSignup-login').hide() : null;
                    $('.loginSignup-signup #signup-form .fldSet0').show();
                }
            }
                $(window).scroll(function () {
                    if (nav_flyout_shopAll.is(':visible')) {
                        //if (elItem.hasClass('nav-active')) {
                        //    elItem.parent().children('.nav-active').removeClass('nav-active');
                        //    navSubcats.hide();
                        //    navSubcats.find('.nav-subcat').each(function () {
                        //        $(this).hide();
                        //    });
                        //}
                        //nav_flyout_shopAll.hide();
                    }
                    if ($(window).scrollTop() > 50) {
                        $('.scrlAnim').hide();
                        $('.scrlAnimShwShpBtn').show();
                    } else if ($(window).scrollTop() <= 50) {
                        $('.scrlAnim').show();
                        $('.scrlAnimShwShpBtn').hide();
                    }
                });
        });


        // ===== Scroll to Top ====
        $(window).scroll(function () {
            if ($(this).scrollTop() >= 50) {        // If page is scrolled more than 50px
                $('#return-to-top').fadeIn(200);    // Fade in the arrow
            } else {
                $('#return-to-top').fadeOut(200);   // Else fade out the arrow
            }
        });
        $('#return-to-top').click(function () {      // When arrow is clicked
            $('body,html').animate({
                scrollTop: 0                       // Scroll to top of body
            }, 500);
        });


    function block_form() {
                $.loader({
                    className: "blue-with-image",
                    content: ''
                });
            }

            function unblock_form() {
                $.loader('close');
            }

        $('.add-prod-to-cart').on('submit', function (e) {
                e.preventDefault();
                $(".add_to_cart_error").remove();
                block_form();

                // prepare Options Object
                                       
                var options = {
                    url: "{% url 'add_to_cart_thumbnail' %}",
                   
                    success: function (responseText, statusText, xhr, myform) {
                        // alert(responseText.messages);
                        resp = $.parseJSON(responseText);
                        jQuery.post("/cart/get/", {}, function (response) {
                            $("a #cartCount").html(response.cart_item_count);
                        });
                        unblock_form();

                        $.each(resp.messages, function (i, item) {
                            //addMessage(item.message, item.extra_tags + " alert alert-success alert-dismissible ", true);
                            console.log(item.extra_tags)
                            if (item.extra_tags == 'info') {
                                $().toastmessage('showSuccessToast', item.message);
                            } else if (item.extra_tags == 'error') {
                                $().toastmessage('showErrorToast', item.message);
                            } else {
                                $().toastmessage('showWarningToast', item.message);
                            }

                        });
                    },

                    error: function (resp) {
                        unblock_form();

                        // console.log(resp,'-9999999999');
                        // alert(resp.responseText);
                        // render errors in form fields
                        var errors = JSON.parse(resp.responseText);
                        for (error in errors) {
                            if ($('#div_id_' + error).hasClass('has-error')) {
                            } else {
                                $("#form_ajax_error").show();

                                var id = '#id_' + error;
                                $(id).parent('div').append("<p class='add_to_cart_error' style='color:red'>" + errors[error] + "</p>");
                            }
                        }
                        setTimeout(function () {
                            $("#form_ajax_error").hide();
                        }, 5000);
                    }
                };
                $(this).ajaxSubmit(options);
            });



       