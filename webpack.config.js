const path = require("path");
const webpack = require('webpack');
const BundleTracker = require('webpack-bundle-tracker');
// const MiniCssExtractPlugin = require('mini-css-extract-plugin');
// const autoprefixer = require('autoprefixer');
const CleanWebpackPlugin = require('clean-webpack-plugin');

const resolve = path.resolve.bind(path, __dirname);

// the path(s) that should be cleaned
let pathsToClean = [
    './static/dist/bundles'
];

// the clean options to use
let cleanOptions = {
    // Absolute path to your webpack root folder (paths appended to this)
    // Default: root of your package
    root: __dirname,

    // Write logs to console.
    verbose: true,

    // Use boolean "true" to test/emulate delete. (will not remove files).
    // Default: false - remove files
    dry: false,

    // If true, remove files on recompile.
    // Default: false
    watch: false,

    // Instead of removing whole path recursively,
    // remove all path's content with exclusion of provided immediate children.
    // Good for not removing shared files from build directories.
    exclude: [],

    // allow the plugin to clean folders outside of the webpack root.
    // Default: false - don't allow clean folder outside of the webpack root
    allowExternal: false,

    // perform clean just before files are emitted to the output dir
    // Default: false
    beforeEmit: false
};


module.exports = {
    context: __dirname,

    entry: './static/src/admin_dashboard/index',

    output: {
        path: path.resolve('./static/dist/bundles/'),
        filename: "[name]-[hash].js",
        publicPath: './static/dist/bundles/'
    },

    plugins: [
        new BundleTracker({filename: './webpack-stats.json'}),
        new CleanWebpackPlugin(pathsToClean, cleanOptions),
    ],
    module: {
        rules: [
            {
                test: /\.js$/,
                exclude: /node_modules/,
                use: ['babel-loader']
            },
            // {
            //     test: /\.scss$/,
            //     use: [
            //         MiniCssExtractPlugin.loader,
            //         {
            //             loader: 'css-loader',
            //             options: {
            //                 'sourceMap': true
            //             }
            //         },
            //         {
            //             loader: 'postcss-loader',
            //             options: {
            //                 'sourceMap': true,
            //                 'plugins': function () {
            //                     return [autoprefixer];
            //                 }
            //             }
            //         },
            //         {
            //             loader: 'sass-loader',
            //             options: {
            //                 'sourceMap': true
            //             }
            //         }
            //     ]
            // },
            {
                test: /\.(eot|otf|png|svg|jpg|ttf|woff|woff2)(\?v=[0-9.]+)?$/,
                // loader: fileLoaderPath,
                // include: [
                //     resolve('node_modules')
                //     // resolve('saleor/static/fonts'),
                //     // resolve('saleor/static/images'),
                //     // resolve('saleor/static/dashboard/images')
                // ]
            }

        ]
    },
    resolve: {
        extensions: ['*', '.js', '.jsx'],
        alias: {
            'prop-types$': 'prop-types/prop-types.min.js'
        }
    }

};
