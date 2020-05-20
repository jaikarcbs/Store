module.exports = function(grunt) {

    grunt.initConfig({
        pkg: grunt.file.readJSON('package.json'),
        concat: {
            css: {
                src: [
                    'static/dist/bootstrap.min.css',
                    'static/dist/slick.css',
                    'static/dist/slick-theme.css',
                    'static/dist/ionicons.min.css',
                    'static/dist/jquery-ui.min.css',
                    'static/dist/rateit.css',
                    'static/dist/jquery.loader.min.css',
                    'static/dist/yamm.css',
                    'static/dist/dataTables.bootstrap.min.css',
                ],

                    dest: 'static/dist/vendor.min.css'
            },
            js: {
                options: {
                 
                    separator: ';'
                },
                src: [    
                    'static/dist/jquery.min.js',
                    'static/dist/bootstrap.min.js',

                    'static/dist/jquery-ui.min.js',

                    'static/dist/ie10-viewport-bug-workaround.js',

                    'static/dist/jquery.rateit.min.js',
                    'static/dist/jquery.form.min.js',
                    'static/dist/jquery.loader.min.js',
                    'static/dist/slick.min.js',

                    'static/dist/jquery.dataTables.min.js',
                    'static/dist/dataTables.bootstrap.min.js',
                ],
                dest: 'static/dist/vendor.min.js'
            }

        },


    });

    // grunt.loadNpmTasks('grunt-contrib-uglify');
    // grunt.loadNpmTasks('grunt-contrib-jshint');
    // grunt.loadNpmTasks('grunt-contrib-qunit');
    // grunt.loadNpmTasks('grunt-contrib-watch');
    grunt.loadNpmTasks('grunt-contrib-concat');

    grunt.registerTask('default', ['concat']);

};
